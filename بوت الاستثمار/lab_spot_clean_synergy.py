#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_spot_clean_synergy.py -- CLEAN seat multiplexing, ZERO engine
mutation, ZERO new generation (preserved books/tapes only, seconds).
Streams (all already candle-generated & seat-consistent upstream):
  SPOT books : v52_engine/m5_kz, v58_engine/x2_s3_fast24 (5 windows)
  V59 LONG   : v71_candle43/fresh__kA_L__* repriced as halal spot
               1.0x (unit = exit/entry-1 - 0.2% RT fee), +/- A1 shield
Combos (priority stream keeps its trades; filler only takes trades
that fit ENTIRELY into free-seat gaps):
  1: m5_kz        + v59_Long
  2: x2_s3fast24  + v59_Long
  3: x2_s3fast24  + v59_Long_A1
  4: dual seats 50/50 (x2 | v59_Long), monthly rebalance
Metrics: window-sum $ (per-window $100 runs), real continuous
compounding from $100, WR%, seat occupancy%, profitable months, DD%."""
from __future__ import annotations
import sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
RES = HERE / "results"
FEE = 0.002
WINS_SPOT = ["W1", "W2", "OLD7", "MOD_Y1", "MOD_Y2"]


def spot_book(sub, arm):
    fs = []
    for w in WINS_SPOT:
        d = pd.read_csv(RES / sub / f"{arm}__{w}__0.csv"); d["win"] = w; fs.append(d)
    d = pd.concat(fs, ignore_index=True)
    for c in ("entry_time", "exit_time"): d[c] = pd.to_datetime(d[c], utc=True, format="mixed")
    d["unit"] = d.net_pnl / d.notional
    return d[["entry_time", "exit_time", "symbol", "unit", "win", "risk_pct"]].sort_values("entry_time").reset_index(drop=True)


def v59_long(a1=False):
    import lab_v71_candle43 as C
    fs = []
    for win in C.ORDER:
        d = pd.read_csv(C.OUT / f"fresh__kA_L__{win}.csv"); d["win"] = win; fs.append(d)
    d = pd.concat(fs, ignore_index=True)
    for c in ("entry_time", "exit_time"): d[c] = pd.to_datetime(d[c], utc=True, format="mixed")
    d = d.sort_values("entry_time").reset_index(drop=True)
    d["side"] = "LONG"
    unit, exits = [], []
    for t in d.itertuples():
        et, u = t.exit_time, float(t.exit_price) / float(t.entry_price) - 1 - FEE
        if a1:
            r = C.ratchet_exit(t)
            if r: u = r[0] * float(t.risk_pct) / 100 - FEE; et = r[1]
        unit.append(u); exits.append(et)
    d["unit"] = unit; d["exit_time"] = exits
    return d[["entry_time", "exit_time", "symbol", "unit", "win", "risk_pct"]]


def multiplex(priority, filler):
    acc = priority.copy(); acc["src"] = "P"
    starts = acc.entry_time.values; ends = acc.exit_time.values
    add = []
    for t in filler.itertuples():
        i = np.searchsorted(starts, np.datetime64(t.entry_time))
        prev_ok = i == 0 or ends[i - 1] <= np.datetime64(t.entry_time)
        next_ok = i >= len(starts) or np.datetime64(t.exit_time) <= starts[i]
        if prev_ok and next_ok: add.append(t)
    if add:
        f = pd.DataFrame([a._asdict() for a in add]); f["src"] = "F"
        acc = pd.concat([acc, f], ignore_index=True).sort_values("entry_time").reset_index(drop=True)
    return acc


def run_money(d, cash0=100.0):
    d = d.sort_values("entry_time").reset_index(drop=True)
    cash = cash0; peak = cash0; dd = 0.0; pnl = []
    for t in d.itertuples():
        p = cash / 1.001 * t.unit; pnl.append(p); cash += p
        peak = max(peak, cash); dd = max(dd, (peak - cash) / peak if peak else 0)
    d["net_pnl"] = pnl
    return d, cash, dd


def report(name, d, cash, dd):
    d = d.sort_values("exit_time")
    monthly = d.groupby(d.exit_time.dt.strftime("%Y-%m")).net_pnl.sum()
    span_h = (d.exit_time.max() - d.entry_time.min()).total_seconds() / 3600
    busy = ((d.exit_time - d.entry_time).dt.total_seconds() / 3600).sum()
    # window-sum: standalone $100 per window present (dual-seat: total $)
    wsum = 0.0
    if "unit" in d.columns:
        for w, g in d.groupby("win"):
            _, c, _ = run_money(g, 100.0); wsum += c - 100.0
    else:
        wsum = d.net_pnl.sum()
    print(f"{name:26} n={len(d):5} winSum=${wsum:+9.2f} compound=${cash:9.2f} WR={(d.net_pnl > 0).mean() * 100:5.1f}% "
          f"seat={busy / span_h * 100:5.1f}% months+={(monthly > 0).sum()}/{len(monthly)} DD={dd * 100:5.1f}%")
    return monthly


def dual_seat(s1, s2):
    ev = []
    for src, d in (("A", s1), ("B", s2)):
        for t in d.itertuples(): ev.append((t.exit_time, t.entry_time, src, t.unit, t.win))
    ev.sort()
    cash = {"A": 50.0, "B": 50.0}; peak = 100.0; dd = 0.0; cur_m = None; rows = []
    for et, ent, src, u, w in ev:
        m = str(et)[:7]
        if cur_m is not None and m != cur_m:
            tot = cash["A"] + cash["B"]; cash = {"A": tot / 2, "B": tot / 2}
        cur_m = m
        p = cash[src] / 1.001 * u; cash[src] += p
        tot = cash["A"] + cash["B"]; peak = max(peak, tot); dd = max(dd, (peak - tot) / peak)
        rows.append({"entry_time": ent, "exit_time": et, "net_pnl": p, "win": w})
    return pd.DataFrame(rows), cash["A"] + cash["B"], dd


if __name__ == "__main__":
    m5 = spot_book("v52_engine", "m5_kz")
    x2 = spot_book("v58_engine", "x2_s3_fast24")
    vl = v59_long(False); vla = v59_long(True)
    print("== singles (reference) ==")
    for nm, d in (("m5_kz alone", m5), ("x2_s3fast24 alone", x2), ("v59_Long alone", vl), ("v59_Long_A1 alone", vla)):
        dd_, c_, dd = run_money(d); report(nm, dd_, c_, dd)
    print("\n== clean combos ==")
    best = None
    for nm, pr, fl in (("1: m5 + v59L", m5, vl), ("2: x2 + v59L", x2, vl), ("3: x2 + v59L_A1", x2, vla)):
        comb = multiplex(pr, fl)
        dd_, c_, dd = run_money(comb); mo = report(nm, dd_, c_, dd)
        print(f"   filler accepted: {(comb.src == 'F').sum()} / {len(fl)} candidate filler trades")
        if best is None or c_ > best[1]: best = (nm, c_, dd_)
    d4, c4, dd4 = dual_seat(x2, vl); mo4 = report("4: dual 50/50 x2|v59L", d4, c4, dd4)
    if c4 > best[1]: best = ("4: dual 50/50 x2|v59L", c4, d4)
    print(f"\n== BEST clean combo: {best[0]} (compound ${best[1]:.2f}) -- monthly return % ==")
    d = best[2].sort_values("exit_time"); cash = 100.0; cur = None; mret = {}
    for t in d.itertuples():
        m = str(t.exit_time)[:7]
        if cur is not None and m != cur: mret[cur] = mret.get(cur, 0.0)
        cur = m
        start_cash = cash; cash += t.net_pnl
        mret[m] = mret.get(m, 0.0) + t.net_pnl / start_cash * 100 if start_cash else 0
    # proper monthly: recompute with month-start equity
    cash = 100.0; cur = None; mstart = 100.0; acc = {}
    for t in d.sort_values("exit_time").itertuples():
        m = str(t.exit_time)[:7]
        if cur is not None and m != cur: mstart = cash
        cur = m; cash += t.net_pnl; acc[m] = (cash - mstart) / mstart * 100
    for m, v in sorted(acc.items()): print(f"  {m}: {v:+6.2f}%")
    arr = np.array(list(acc.values()))
    print(f"  months={len(arr)} positive={(arr > 0).sum()} avg={arr.mean():+.2f}% median={np.median(arr):+.2f}% best={arr.max():+.1f}% worst={arr.min():+.1f}%")
