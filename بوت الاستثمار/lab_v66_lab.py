#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_v66_lab.py -- v66 pure arms (champion exits untouched pre-T1):
  n1 : engine arm V66_MODE=n1 (post-T1 consumed-target floor)
  n2 : base engine + conviction seat at merge (score5 grades)
  n2b: n2/chrono + dead-seat swap (merge-level, tape-priced exits)
  n3 : n1 engine + conviction seat
USAGE: lab_v66_lab.py <n1|n3> <wins csv> | n2 <wins csv> | n2b <wins csv>
Checkpoints: results/v66_resim/ (n1), results/v65_resim/ (base reuse)."""
from __future__ import annotations
import json, sys, time
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import strategy_v59_futures_engine as SF
import lab_v50_tournament as T
import lab_v61_futures as L61
import lab_v61_report as R
import lab_v65_dol_lab as LAB

OUT = T.RES / "v66_resim"; OUT.mkdir(parents=True, exist_ok=True)
DATA = HERE / "data" / "binance_5m"
INV = HERE / "data" / "binance_5m_inv"
WINS66 = dict(LAB.WINS65)
FCOST = 0.0004


def run_pass66(mode, win, data_dir, atag="n1", frac=1.0):
    name = f"{atag}__{mode}__{win}__b0"
    p = OUT / f"{name}.csv"
    if p.exists():
        return pd.read_csv(p)
    T.S = SF
    L61._CFG.update(anchor=True, patience=False)
    L61.apply_fut("kA_L", 0)
    SF.FUT_PEN_POLICY = ""; SF.FUT_LIVE_START_TS = None
    SF.V65_MODE = "off"; SF.V66_MODE = "n1"; SF.V66_FLOOR_FRAC = frac
    SF.V32_DATA_DIR = str(data_dir)
    a, b = WINS66[win]
    run = SF.run_backtest(SF.v34_data_dir(), a, b, warmup_days=60, tag=name)
    df = pd.DataFrame(run["trades"])
    df.to_csv(p, index=False)
    print(f"[{name}] n={len(df)}", flush=True)
    return df


def _rescale(m: pd.DataFrame) -> pd.DataFrame:
    m = m.sort_values("entry_time").reset_index(drop=True)
    cash = 100.0; pn = []; nt = []
    for tr in m.itertuples():
        unit = float(tr.net_pnl) / float(tr.notional) if float(tr.notional) > 0 else 0.0
        notional = cash / (1.0 + FCOST)
        pn.append(round(notional * unit, 6)); nt.append(round(notional, 4)); cash += pn[-1]
    m["net_pnl"] = pn; m["notional"] = nt
    return m


def _summ(tag, book):
    w, l = book[book.net_pnl > 0], book[book.net_pnl < 0]
    eq = 100 + book.sort_values("exit_time").net_pnl.cumsum()
    dd = float(((eq.cummax() - eq) / eq.cummax()).max() * 100) if len(eq) else 0.0
    s = {"arm": tag, "n": int(len(book)), "net": round(float(book.net_pnl.sum()), 2),
         "pf": round(float(w.net_pnl.sum() / -l.net_pnl.sum()), 3) if len(l) and l.net_pnl.sum() != 0 else 0.0,
         "wr": round(100.0 * float((book.net_pnl > 0).mean()), 1), "maxdd": round(dd, 1),
         "tails_R5": int((book.R >= 5).sum()), "tails_R10": int((book.R >= 10).sum())}
    (OUT / f"{tag}__summary.json").write_text(json.dumps(s, indent=1))
    print("SUMMARY", json.dumps(s), flush=True)
    return s


def build_n1(wins, seat="chrono", tag="n1"):
    frac = 0.70 if tag in ("n1b", "n3b") else 1.0
    rows = []
    for win in wins:
        L = run_pass66("kA_L", win, DATA, tag, frac).copy(); L["side"] = "LONG"
        S = run_pass66("kA_S", win, str(INV), tag, frac).copy(); S["side"] = "SHORT"
        for d in (L, S):
            d["entry_time"] = pd.to_datetime(d.entry_time, utc=True, format="mixed")
            d["exit_time"] = pd.to_datetime(d.exit_time, utc=True, format="mixed")
        all_ = pd.concat([L, S], ignore_index=True)
        m = _seat_merge(all_, seat)
        m["win"] = win
        rows.append(m)
        print(f"[{tag}] {win} merged n={len(m)} net={m.net_pnl.sum():+.2f}", flush=True)
    book = pd.concat(rows, ignore_index=True).sort_values("entry_time")
    book.to_csv(OUT / f"{tag}__BOOK.csv", index=False)
    return _summ(tag, book)


def _grade(tr) -> int:
    try:
        return int(R.score5(tr))
    except Exception:
        return 0


def _seat_merge(all_: pd.DataFrame, seat: str) -> pd.DataFrame:
    all_ = all_.sort_values("entry_time").reset_index(drop=True)
    if seat == "conviction":
        cand = all_.copy()
        cand["gr"] = [_grade(tr) for tr in cand.itertuples()]
        taken, acc = [], []
        for tr in cand.sort_values(["gr", "entry_time"], ascending=[False, True]).itertuples():
            if all(tr.entry_time >= t[1] or tr.exit_time <= t[0] for t in taken):
                taken.append((tr.entry_time, tr.exit_time)); acc.append(tr)
        m = pd.DataFrame([t.__dict__ for t in acc]) if acc else all_.iloc[0:0].copy()
        if "gr" in m: m = m.drop(columns=["gr"])
        return _rescale(m) if len(m) else m
    acc, last = [], None
    for _, tr in all_.iterrows():
        if last is None or tr.entry_time >= last:
            acc.append(tr); last = tr.exit_time
    return _rescale(pd.DataFrame(acc).reset_index(drop=True))


# ------------------------------------------------------------------ n2b
_tape_cache: dict = {}

def _tape(sym: str, inv: bool) -> pd.DataFrame:
    key = ("I" if inv else "N") + sym
    if key in _tape_cache:
        return _tape_cache[key]
    d = (INV if inv else DATA) / f"{sym}_5m"
    df = pd.concat([pd.read_csv(f) for f in sorted(d.glob("*.csv.gz"))], ignore_index=True)
    df["Datetime"] = pd.to_datetime(df["Datetime"], utc=True)
    df = df.drop_duplicates("Datetime").sort_values("Datetime").reset_index(drop=True)
    _tape_cache[key] = df
    return df


def _path_stats(tr, t_now):
    """(cur_R, mfe_R_so_far) of open trade at t_now on engine-space tape."""
    sym = str(tr.symbol).replace("_5m", "")
    df = _tape(sym, str(tr.side) == "SHORT")
    w = df[(df.Datetime >= tr.entry_time) & (df.Datetime <= t_now)]
    if len(w) == 0:
        return None, None
    entry = float(tr.entry_price); risk = abs(entry - float(tr.stop_price))
    if risk <= 0:
        return None, None
    cur = (float(w.Close.iloc[-1]) - entry) / risk
    mfe = (float(w.High.max()) - entry) / risk
    px = float(w.Close.iloc[-1])
    return (cur, mfe, px)


def build_n2b(wins):
    rows = []
    TF_MIN = {"5min": 5, "15min": 15, "30min": 30, "1h": 60}
    for win in wins:
        L = LAB.run_pass("kA_L", win, DATA, "base", 0).copy(); L["side"] = "LONG"
        S = LAB.run_pass("kA_S", win, str(INV), "base", 0).copy(); S["side"] = "SHORT"
        for d in (L, S):
            d["entry_time"] = pd.to_datetime(d.entry_time, utc=True, format="mixed")
            d["exit_time"] = pd.to_datetime(d.exit_time, utc=True, format="mixed")
        cand = pd.concat([L, S], ignore_index=True).sort_values("entry_time").reset_index(drop=True)
        cand["gr"] = [_grade(tr) for tr in cand.itertuples()]
        acc = []; open_i = None; swaps = 0
        cand = cand.to_dict("records")
        for i, tr in enumerate(cand):
            if open_i is None:
                acc.append(i); open_i = i; continue
            op = cand[open_i]
            if tr["entry_time"] >= op["exit_time"]:
                acc.append(i); open_i = i; continue
            # seat busy: elite signal vs dead weak seat?
            if tr["gr"] >= 3 and op["gr"] <= 1:
                tfm = TF_MIN.get(str(op["exec_tf"]), 5)
                age_bars = (tr["entry_time"] - op["entry_time"]).total_seconds() / 60.0 / tfm
                st = _path_stats(pd.Series(op), tr["entry_time"])
                if age_bars >= 6 and st and st[0] is not None and st[0] < 0.5 and st[1] < 1.2:
                    # close the dead seat at tape close, reprice pnl by R
                    cur_R, _, px = st
                    op_rec = cand[open_i]
                    if float(op_rec["R"]) != 0:
                        ratio = cur_R / float(op_rec["R"])
                        op_rec["net_pnl"] = float(op_rec["net_pnl"]) * ratio
                    op_rec["exit_time"] = tr["entry_time"]; op_rec["exit_price"] = px
                    op_rec["R"] = round(cur_R, 2); op_rec["exit_reason"] = "N2B_SEAT_SWAP"
                    acc.append(i); open_i = i; swaps += 1
        m = pd.DataFrame([cand[i] for i in acc])
        if "gr" in m: m = m.drop(columns=["gr"])
        m = _rescale(m); m["win"] = win
        rows.append(m)
        print(f"[n2b] {win} merged n={len(m)} net={m.net_pnl.sum():+.2f} swaps={swaps}", flush=True)
    book = pd.concat(rows, ignore_index=True).sort_values("entry_time")
    book.to_csv(OUT / "n2b__BOOK.csv", index=False)
    return _summ("n2b", book)


if __name__ == "__main__":
    arm = sys.argv[1]; wins = sys.argv[2].split(",")
    t0 = time.time()
    if arm == "n1":
        build_n1(wins, "chrono", "n1")
    elif arm == "n1b":
        build_n1(wins, "chrono", "n1b")
    elif arm == "n3":
        build_n1(wins, "conviction", "n3")
    elif arm == "n3b":
        build_n1(wins, "conviction", "n3b")
    elif arm == "n2":
        LAB.build("base", wins, 0, seat="conviction")
    elif arm == "n2b":
        build_n2b(wins)
    print(f"done in {time.time()-t0:.0f}s", flush=True)
