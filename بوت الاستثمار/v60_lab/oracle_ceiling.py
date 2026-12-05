#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Oracle ceiling (analysis only, no rule change, B_sealed never touched).

Per coin (base 8), from 1h closes: ZigZag up-waves at fixed thresholds
5/8/12% (pre-fixed, never tuned). Monthly oracle ceiling: dynamic
programming over time, single 100% balance, long only, either cash or
inside ONE coin's up-wave, no overlap; each wave pays 0.20% round-trip
(factor x0.998). A wave counts in a month only if trough and peak both
fall inside that month. Bot = x2 through_1bp slippage=2 fee=10 books
(phase24b checkpoints); bot monthly return on the closed-trade equity
curve. Outputs CSV checkpoints + a tables-only markdown report.
"""
from __future__ import annotations
import json, sys
from bisect import bisect_right
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = ROOT / "results" / "v60" / "oracle"
CACHE = OUT / "h1_cache"
LEGACY = ROOT / "data" / "binance_5m"
PARQUET = ROOT / "data" / "binance_5m_v60"
BASE8 = ["BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT", "ADAUSDT",
         "AVAXUSDT", "LINKUSDT"]
WINDOWS = {"IS": ("2023-01-01", "2024-12-31"),
           "OOS_A": ("2025-01-01", "2026-11-30"),
           "B_open": ("2019-01-01", "2021-12-31"),
           "OOS_C": ("2023-01-01", "2026-11-30")}
THRS = (0.05, 0.08, 0.12)
COST = 0.002


def h1_closes(sym, src):
    """1h closes (stamp = bar close, UTC) for one symbol/source, cached."""
    CACHE.mkdir(parents=True, exist_ok=True)
    ck = CACHE / f"{sym}_{src}.csv.gz"
    if ck.exists():
        d = pd.read_csv(ck, parse_dates=["ts"])
        return _naive(d.ts), d.close.to_numpy()
    if src == "parquet":
        df = pd.read_parquet(PARQUET / f"{sym}_5m.parquet",
                             columns=["Datetime", "close"])
        df["ts"] = pd.to_datetime(df.Datetime)
    else:
        fs = sorted((LEGACY / f"{sym}_5m").glob("*.csv.gz"))
        df = pd.concat([pd.read_csv(f, usecols=["Datetime", "Close"])
                        for f in fs], ignore_index=True)
        df["ts"] = pd.to_datetime(df.Datetime)
        df = df.rename(columns={"Close": "close"})
    df = df.sort_values("ts")
    g = df.groupby(df.ts.dt.floor("h")).close.last()
    out = pd.DataFrame({"ts": g.index + pd.Timedelta(hours=1),
                        "close": g.values})
    out.to_csv(ck, index=False, compression="gzip")
    return _naive(out.ts), out.close.to_numpy()


def _naive(ts):
    if getattr(ts.dt, "tz", None) is not None:
        return ts.dt.tz_convert("UTC").dt.tz_localize(None)
    return ts


def zigzag_waves(ts, c, thr):
    """Confirmed trough->peak up-waves. A pivot is confirmed only when
    price reverses >= thr from the running extreme (causal ZigZag)."""
    waves, piv = [], []
    lo = hi = c[0]; lo_i = hi_i = 0; state = "seek"
    for i in range(1, len(c)):
        p = c[i]
        if state == "seek":
            if p < lo: lo, lo_i = p, i
            if p > hi: hi, hi_i = p, i
            if p >= lo * (1 + thr):
                piv.append((lo_i, lo, "L")); state = "up"; hi, hi_i = p, i
            elif p <= hi * (1 - thr):
                piv.append((hi_i, hi, "H")); state = "down"; lo, lo_i = p, i
        elif state == "up":
            if p > hi: hi, hi_i = p, i
            if p <= hi * (1 - thr):
                piv.append((hi_i, hi, "H")); state = "down"; lo, lo_i = p, i
        else:
            if p < lo: lo, lo_i = p, i
            if p >= lo * (1 + thr):
                piv.append((lo_i, lo, "L")); state = "up"; hi, hi_i = p, i
    for (i0, p0, k0), (i1, p1, k1) in zip(piv, piv[1:]):
        if k0 == "L" and k1 == "H":
            waves.append(dict(trough_ts=ts.iloc[i0], peak_ts=ts.iloc[i1],
                              trough_px=float(p0), peak_px=float(p1),
                              gross=float(p1 / p0 - 1)))
    return waves


def dp_ceiling(waves):
    """Max compounded factor from non-overlapping waves (any coins)."""
    if not waves:
        return 0.0, 0
    w = sorted(waves, key=lambda x: x["peak_ts"])
    ends = [x["peak_ts"] for x in w]
    best = [1.0] * (len(w) + 1); take = [0] * (len(w) + 1)
    for i, x in enumerate(w, 1):
        j = bisect_right(ends, x["trough_ts"], 0, i - 1)
        cand = best[j] * (1 + x["gross"]) * (1 - COST)
        if cand > best[i - 1]:
            best[i] = cand; take[i] = take[j] + 1
        else:
            best[i] = best[i - 1]; take[i] = take[i - 1]
    return best[-1] - 1, take[-1]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    # ---- waves per window (extracted on the window's own 1h series) ---
    all_waves = {}
    for wname, (a, b) in WINDOWS.items():
        src = "parquet" if wname == "B_open" else "legacy"
        rows = []
        for sym in BASE8:
            ts, c = h1_closes(sym, src)
            m = (ts >= a) & (ts <= pd.Timestamp(b) + pd.Timedelta(days=1))
            tsw = ts[m].reset_index(drop=True); cw = c[m.to_numpy()]
            for thr in THRS:
                for wv in zigzag_waves(tsw, cw, thr):
                    rows.append(dict(symbol=sym, thr=thr, **wv))
        W = pd.DataFrame(rows)
        W.to_csv(OUT / f"waves_{wname}.csv", index=False)
        all_waves[wname] = W
        print(f"{wname}: waves " +
              ", ".join(f"{int(t*100)}%={int((W.thr==t).sum())}" for t in THRS),
              flush=True)

    # ---- monthly market returns (equal-weight basket, 1h closes) -----
    market = {}
    for wname, (a, b) in WINDOWS.items():
        src = "parquet" if wname == "B_open" else "legacy"
        per = {}
        for sym in BASE8:
            ts, c = h1_closes(sym, src)
            s = pd.Series(c, index=ts)
            s = s[(s.index >= a) & (s.index <= pd.Timestamp(b) + pd.Timedelta(days=1))]
            per[sym] = s.groupby(s.index.strftime("%Y-%m")).apply(
                lambda x: x.iloc[-1] / x.iloc[0] - 1)
        market[wname] = pd.DataFrame(per).mean(axis=1)

    # ---- bot monthly returns from phase24b books ----------------------
    botmon, botbooks = {}, {}
    for wname in WINDOWS:
        ck = (ROOT / "results" / "v60" / "phase24b" /
              f"x2__{wname}__through_1bp__s2__f10.0.csv")
        tr = pd.read_csv(ck)
        tr["entry_time"] = pd.to_datetime(tr.entry_time, utc=True, format="mixed")
        tr["exit_time"] = pd.to_datetime(tr.exit_time, utc=True, format="mixed")
        botbooks[wname] = tr
        tr = tr.sort_values("exit_time")
        eq = (100 + tr.net_pnl.cumsum())
        months = pd.period_range(WINDOWS[wname][0], WINDOWS[wname][1], freq="M")
        vals, prev = {}, 100.0
        eqs = pd.Series(eq.values, index=tr.exit_time)
        for mo in months:
            end = (mo + 1).start_time.tz_localize("UTC")
            upto = eqs[eqs.index < end]
            cur = float(upto.iloc[-1]) if len(upto) else prev
            vals[str(mo)] = cur / prev - 1
            prev = cur
        botmon[wname] = pd.Series(vals)
        print(f"{wname}: bot trades={len(tr)} final=${100 + tr.net_pnl.sum():.2f}",
              flush=True)

    # ---- monthly table -------------------------------------------------
    tables = {}
    for wname in WINDOWS:
        W = all_waves[wname]
        months = pd.period_range(WINDOWS[wname][0], WINDOWS[wname][1], freq="M")
        rows = []
        for mo in months:
            ms, me = mo.start_time, (mo + 1).start_time
            row = {"month": str(mo), "market_pct": market[wname].get(str(mo), np.nan) * 100,
                   "bot_pct": botmon[wname].get(str(mo), 0.0) * 100}
            for thr in THRS:
                sel = [wv for wv in W[W.thr == thr].itertuples()
                       if ms <= pd.Timestamp(wv.trough_ts) and pd.Timestamp(wv.peak_ts) < me]
                sel = [dict(trough_ts=pd.Timestamp(x.trough_ts),
                            peak_ts=pd.Timestamp(x.peak_ts), gross=x.gross) for x in sel]
                ceil, used = dp_ceiling(sel)
                row[f"ceil{int(thr*100)}_pct"] = ceil * 100
                row[f"ceil{int(thr*100)}_waves_used"] = used
                row[f"capture{int(thr*100)}"] = (row["bot_pct"] / (ceil * 100)
                                                 if ceil > 0 else np.nan)
            rows.append(row)
        T = pd.DataFrame(rows)
        T.to_csv(OUT / f"monthly_{wname}.csv", index=False)
        tables[wname] = T
        print(f"{wname}: monthly table {len(T)} rows", flush=True)

    # ---- summary -------------------------------------------------------
    srows = []
    for wname, T in tables.items():
        for thr in THRS:
            c = f"ceil{int(thr*100)}_pct"; cap = f"capture{int(thr*100)}"
            for grp, sub in (("bull", T[T.market_pct >= 0]), ("bear", T[T.market_pct < 0])):
                srows.append(dict(window=wname, thr_pct=int(thr * 100), group=grp,
                                  n_months=len(sub),
                                  n_ceil_ge20=int((sub[c] >= 20).sum()),
                                  n_ceil_ge60=int((sub[c] >= 60).sum()),
                                  n_ceil_ge100=int((sub[c] >= 100).sum()),
                                  mean_ceil_pct=float(sub[c].mean()),
                                  mean_capture=float(sub[cap].mean())))
    S = pd.DataFrame(srows)
    S.to_csv(OUT / "summary.csv", index=False)

    # ---- worst-10 bot months (union basis: B_open + OOS_C) ------------
    W8 = all_waves["OOS_C"]; W8b = all_waves["B_open"]
    cand = []
    for wname in ("B_open", "OOS_C"):
        for _, r in tables[wname].iterrows():
            cand.append((r.bot_pct, wname, r.month))
    cand.sort()
    wrows = []
    for bot_pct, wname, mstr in cand[:10]:
        W = all_waves[wname]; tr = botbooks[wname]
        mo = pd.Period(mstr); ms, me = mo.start_time.tz_localize("UTC"), (mo + 1).start_time.tz_localize("UTC")
        sel = W[(W.thr == 0.08)]
        sel = sel[(pd.to_datetime(sel.trough_ts, utc=True) >= ms) &
                  (pd.to_datetime(sel.peak_ts, utc=True) < me)]
        entered = 0; reasons = {"seat_occupied": 0, "coin_cooldown_proxy": 0,
                                "portfolio_cooldown_proxy": 0, "saturday_ban": 0,
                                "no_signal": 0}
        exits_sorted = tr.sort_values("exit_time")
        for wv in sel.itertuples():
            t0 = pd.to_datetime(wv.trough_ts, utc=True)
            t1 = pd.to_datetime(wv.peak_ts, utc=True)
            hit = tr[(tr.symbol == wv.symbol + "_5m") & (tr.entry_time >= t0) &
                     (tr.entry_time <= t1)]
            if len(hit):
                entered += 1; continue
            overlap = tr[(tr.entry_time <= t1) & (tr.exit_time >= t0)]
            if len(overlap):
                reasons["seat_occupied"] += 1; continue
            same_exit = tr[(tr.symbol == wv.symbol + "_5m") &
                           (tr.exit_time >= t0 - pd.Timedelta(days=14)) &
                           (tr.exit_time < t0)]
            if len(same_exit):
                reasons["coin_cooldown_proxy"] += 1; continue
            prev2 = exits_sorted[exits_sorted.exit_time < t0].tail(2)
            if len(prev2) == 2 and (prev2.net_pnl < 0).all():
                reasons["portfolio_cooldown_proxy"] += 1; continue
            if t0.dayofweek == 5:
                reasons["saturday_ban"] += 1; continue
            reasons["no_signal"] += 1
        wrows.append(dict(window=wname, month=mstr, bot_pct=bot_pct,
                          waves8_available=len(sel), waves8_entered=entered,
                          **reasons))
    WD = pd.DataFrame(wrows)
    WD.to_csv(OUT / "worst10.csv", index=False)
    print(S.to_string(index=False)); print(WD.to_string(index=False))
    print("ORACLE DONE", flush=True)


if __name__ == "__main__":
    main()
