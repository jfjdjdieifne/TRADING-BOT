#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_v65_dol_autopsy.py -- Phase-1 forensic autopsy for the DOL brain.

Q1: how s.target / TARGET_REJECTION / V50_FLOOR_EXEC / structural trail
    actually work (documented from engine source, line-anchored).
Q2: for every champion trade with MFE>=+2.5R that closed < +0.5R
    (the "bounced" set), what stood at the MFE peak bar on the true 5m
    tape: s.target front-run / opposing 15m-1H swing sweep / PDH-PDL /
    wick rejection / CISD follow-through. Autopsy labelling only
    (obstacle labels use bars up to the peak bar; nothing here trades).
Outputs: results/v65_autopsy.json + results/v65_autopsy_trades.csv
"""
from __future__ import annotations
import json, sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
RES = HERE / "results"
DATA = HERE / "data" / "binance_5m"
WINS = ("OLD7", "W1", "W2", "MOD_Y1", "MOD_Y2", "NOV26")

_tape_cache: dict[str, pd.DataFrame] = {}
INV = HERE / "data" / "binance_5m_inv"


def tape(sym: str, inv: bool = False) -> pd.DataFrame:
    key = ("INV:" if inv else "") + sym
    if key in _tape_cache:
        return _tape_cache[key]
    d = (INV if inv else DATA) / f"{sym}_5m"
    frames = [pd.read_csv(f) for f in sorted(d.glob("*.csv.gz"))]
    df = pd.concat(frames, ignore_index=True)
    df["Datetime"] = pd.to_datetime(df["Datetime"], utc=True)
    df = df.drop_duplicates("Datetime").sort_values("Datetime").reset_index(drop=True)
    _tape_cache[key] = df
    return df


def pivots(x: np.ndarray, left=2, right=2, kind="high"):
    out = []
    for i in range(left, len(x) - right):
        seg = x[i - left:i + right + 1]
        if kind == "high" and x[i] == seg.max() and (seg[:left] < x[i]).all() and (seg[left + 1:] <= x[i]).all():
            out.append((i, x[i]))
        if kind == "low" and x[i] == seg.min() and (seg[:left] > x[i]).all() and (seg[left + 1:] >= x[i]).all():
            out.append((i, x[i]))
    return out


def analyse_trade(tr) -> dict:
    sym = tr.symbol.replace("_5m", "")
    # SHORT book prices live in inverted space (1/px): analyse every trade
    # as a LONG in its own engine space on the matching tape.
    df = tape(sym, inv=(tr.side == "SHORT"))
    t0 = pd.Timestamp(tr.entry_time); t1 = pd.Timestamp(tr.exit_time)
    w = df[(df.Datetime >= t0) & (df.Datetime <= t1)].reset_index(drop=True)
    long = True
    entry = float(tr.entry_price); risk = abs(entry - float(tr.stop_price))
    if len(w) == 0 or risk <= 0:
        return {"ok": False}
    fav = (w.High.values - entry) / risk if long else (entry - w.Low.values) / risk
    pk = int(np.argmax(fav)); mfe5 = float(fav[pk])
    pb = w.iloc[pk]
    tgt_R = float(tr.entry_target_R) if pd.notna(tr.entry_target_R) else np.nan
    frac = mfe5 / tgt_R if tgt_R and tgt_R > 0 else np.nan
    # ---- candle-shape labels at / after the peak bar (5m lens) ----
    o, h, l, c = float(pb.Open), float(pb.High), float(pb.Low), float(pb.Close)
    rng = max(h - l, 1e-12)
    if long:
        wick_rej = (h - max(o, c)) / rng >= 0.45 and c < (h + l) / 2
    else:
        wick_rej = (min(o, c) - l) / rng >= 0.45 and c > (h + l) / 2
    cisd2 = False; engulf = False
    for j in (pk + 1, pk + 2):
        if j >= len(w):
            break
        b = w.iloc[j]
        if long:
            if float(b.Close) < l: cisd2 = True
            if float(b.Close) < float(b.Open) and float(b.Close) <= o and float(b.Open) >= c: engulf = True
        else:
            if float(b.Close) > h: cisd2 = True
            if float(b.Close) > float(b.Open) and float(b.Close) >= o and float(b.Open) <= c: engulf = True
    # ---- opposing swing obstacle (15m & 1H, pivots confirmed by peak) ----
    swing_swept = False; swing_near = False; swing_tf = ""
    hist = df[df.Datetime <= pb.Datetime].tail(60 * 24 * 20)  # <=20 days
    for tf, rule in (("15min", "15min"), ("1h", "1h")):
        r = hist.set_index("Datetime").resample(rule).agg(
            Open=("Open", "first"), High=("High", "max"),
            Low=("Low", "min"), Close=("Close", "last")).dropna().reset_index()
        if len(r) < 10:
            continue
        arr = (r.High.values if long else r.Low.values)
        pv = pivots(arr, kind="high" if long else "low")
        # swings that existed strictly before the peak bar's own TF bar
        cand = [(i, v) for (i, v) in pv if r.Datetime.iloc[min(i + 2, len(r) - 1)] <= pb.Datetime]
        if not cand:
            continue
        if long:
            beyond = [v for (i, v) in cand if v > entry]
            if beyond:
                sw = min(beyond)
                if h >= sw: swing_near = True; swing_tf = tf
                if h > sw and c < sw: swing_swept = True
        else:
            beyond = [v for (i, v) in cand if v < entry]
            if beyond:
                sw = max(beyond)
                if l <= sw: swing_near = True; swing_tf = tf
                if l < sw and c > sw: swing_swept = True
        if swing_swept:
            break
    # ---- PDH / PDL sweep ----
    day0 = pb.Datetime.normalize()
    prev = df[(df.Datetime >= day0 - pd.Timedelta(days=1)) & (df.Datetime < day0)]
    pd_swept = False
    if len(prev):
        if long:
            pdh = prev.High.max(); pd_swept = bool(h > pdh and c < pdh)
        else:
            pdl = prev.Low.min(); pd_swept = bool(l < pdl and c > pdl)
    counter_htf = (tr.nar_flow_4h == "BEAR")  # engine space (shorts inverted)
    return {"ok": True, "mfe_5m_R": round(mfe5, 2), "frac_to_T1": round(float(frac), 3) if frac == frac else None,
            "reached_T1": bool(frac >= 0.98) if frac == frac else False,
            "front_run_80_98": bool(0.80 <= frac < 0.98) if frac == frac else False,
            "wick_rejection_peak": bool(wick_rej), "cisd_or_engulf_2bar": bool(cisd2 or engulf),
            "swing_swept": bool(swing_swept), "swing_near": bool(swing_near), "swing_tf": swing_tf,
            "pd_swept": pd_swept, "counter_htf_4h": bool(counter_htf),
            "peak_time": str(pb.Datetime)}


def main():
    books = []
    for wname in WINS:
        b = pd.read_csv(RES / "v61_engine" / f"k1_bi_anchored_1x__{wname}__0.csv")
        b["win"] = wname; books.append(b)
    book = pd.concat(books, ignore_index=True)
    book["entry_time"] = pd.to_datetime(book.entry_time, utc=True, format="mixed")
    book["exit_time"] = pd.to_datetime(book.exit_time, utc=True, format="mixed")
    book = book.sort_values("entry_time").reset_index(drop=True)
    print(f"book n={len(book)} net={book.net_pnl.sum():+.2f}")
    bounced = book[(book.mfe_R >= 2.5) & (book.R < 0.5)].copy()
    big = book[book.mfe_R >= 2.5]
    print(f"MFE>=2.5R: {len(big)} | bounced (closed<0.5R): {len(bounced)} "
          f"| giveback_R sum={float((bounced.mfe_R-bounced.R).sum()):.1f}")
    rows = []
    for i, tr in enumerate(bounced.itertuples()):
        a = analyse_trade(tr)
        a.update({"symbol": tr.symbol, "side": tr.side, "exec_tf": tr.exec_tf,
                  "entry_time": str(tr.entry_time), "exit_reason": tr.exit_reason,
                  "mfe_R_book": tr.mfe_R, "R_book": round(float(tr.R), 2),
                  "pnl_book": round(float(tr.net_pnl), 2), "entry_target_R": tr.entry_target_R,
                  "counter_htf_4h": a.get("counter_htf_4h", False), "win": tr.win})
        rows.append(a)
        if (i + 1) % 40 == 0:
            print(f"  {i+1}/{len(bounced)}", flush=True)
    df = pd.DataFrame(rows)
    ok = df[df.ok == True]  # noqa: E712
    n = len(ok)
    def pct(mask): return round(100.0 * float(mask.mean()), 1) if n else 0.0
    summary = {
        "book_n": int(len(book)), "book_net": round(float(book.net_pnl.sum()), 2),
        "mfe_ge_2p5_n": int(len(big)), "bounced_n": int(len(bounced)),
        "analysed_ok": int(n),
        "giveback_R_total": round(float((bounced.mfe_R - bounced.R).sum()), 1),
        "giveback_usd_if_banked_at_half": None,
        "peak_obstacle_pct": {
            "reached_or_passed_T1_frac>=0.98": pct(ok.reached_T1),
            "front_run_80_98pct_of_T1": pct(ok.front_run_80_98),
            "below_80pct_of_T1": pct(~ok.reached_T1 & ~ok.front_run_80_98),
            "opposing_15m_1H_swing_swept_at_peak": pct(ok.swing_swept),
            "opposing_swing_at_or_above_peak": pct(ok.swing_near),
            "PDH_PDL_swept_at_peak": pct(ok.pd_swept),
            "counter_HTF_4h": pct(ok.counter_htf_4h),
        },
        "peak_signal_pct": {
            "wick_rejection_peak_bar": pct(ok.wick_rejection_peak),
            "cisd_or_engulf_within_2bars": pct(ok.cisd_or_engulf_2bar),
            "either_signal": pct(ok.wick_rejection_peak | ok.cisd_or_engulf_2bar),
            "no_signal": pct(~ok.wick_rejection_peak & ~ok.cisd_or_engulf_2bar),
        },
        "bounced_by_exit": bounced.exit_reason.value_counts().to_dict(),
        "bounced_counter_htf_share_pct": round(100.0 * float(ok.counter_htf_4h.mean()), 1) if n else 0.0,
    }
    df.to_csv(RES / "v65_autopsy_trades.csv", index=False)
    (RES / "v65_autopsy.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1))
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
