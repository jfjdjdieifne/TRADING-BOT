#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_spot_truth_check.py -- verify Table-3 of 49ff372 + SHIELD_BE
anatomy + TRUE champion x2_s3fast24 on Nov 2026 (single engine run).
Q1: recompute risk slices in THREE explicit unit systems:
  (a) flat-$100 spot dollars: pnl = 100/1.001 * unit (unit=move-0.2%)
  (b) compounded-path dollars (what 49ff372 printed)
  (c) standalone slice compounding from $100
Q2: x2 book: SHIELD_BE/BREAKEVEN/loss trades that had reached
  MFE>=1.8/2.0/2.5R + static floor estimate (upper bound, disclosed).
Q3: engine run spot stack (x2 config) on 2026-11-01..21, trade list."""
from __future__ import annotations
import sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lab_spot_clean_synergy as L


def compound(d, cash0=100.0):
    cash = cash0
    for t in d.sort_values("entry_time").itertuples(): cash += cash / 1.001 * t.unit
    return round(cash, 2)


if __name__ == "__main__":
    print("=" * 100); print("Q1 -- WHAT WERE TABLE-3 DOLLARS? corrected slices, explicit units"); print("=" * 100)
    streams = {}
    streams["x2_s3fast24"] = L.spot_book("v58_engine", "x2_s3_fast24")
    streams["v59_Long"] = L.v59_long(False)
    for name, d in streams.items():
        d = d.copy(); d["pnl_flat"] = 100 / 1.001 * d.unit
        _, comp_all = None, compound(d)
        print(f"\n-- {name}: full stream compound=${comp_all} | flat-$100 sum=${d.pnl_flat.sum():+.2f} | n={len(d)}")
        print(f"   {'slice':14} {'n':>5} {'WR%':>6} {'flat$ sum':>10} {'slice-compound$':>15} {'compound WITHOUT slice':>22}")
        for lab, m in (("risk<0.30", d.risk_pct < 0.30), ("risk>=0.40", d.risk_pct >= 0.40), ("risk>=0.50", d.risk_pct >= 0.50)):
            s = d[m]; rest = d[~m]
            print(f"   {lab:14} {len(s):5} {(s.pnl_flat > 0).mean() * 100:6.1f} {s.pnl_flat.sum():+10.2f} "
                  f"{compound(s):15.2f} {compound(rest):22.2f}")

    print("\n" + "=" * 100); print("Q2 -- x2 SHIELD_BE/BREAKEVEN anatomy (lock arms only at +3.0R)"); print("=" * 100)
    fs = [pd.read_csv(L.RES / "v58_engine" / f"x2_s3_fast24__{w}__0.csv") for w in L.WINS_SPOT]
    b = pd.concat(fs, ignore_index=True)
    print(f"x2 book trades: {len(b)} | exit reasons top: {dict(b.exit_reason.value_counts().head(5))}")
    for thr in (1.8, 2.0, 2.5):
        reached = b[b.mfe_R >= thr]
        died = reached[reached.net_pnl <= 0]
        sh = reached[reached.exit_reason.isin(["SHIELD_BE", "BREAKEVEN"])]
        print(f"MFE>={thr}R: reached={len(reached)} closed<=0: {len(died)} (SHIELD_BE/BE among reached: {len(sh)}, of which <=0: {(sh.net_pnl <= 0).sum()})")
    # static floor estimate (UPPER BOUND: assumes floor exit always fills at floor, ignores path)
    for floor in (0.5, 1.0):
        tgt = b[(b.mfe_R >= 2.0) & (b.R < floor)]
        gain = ((floor - tgt.R) * tgt.risk_pct / 100 * tgt.notional).sum()
        print(f"static floor +{floor}R @MFE2.0: {len(tgt)} trades would improve, upper-bound gain=${gain:+.2f} over 43m (path ignored)")

    print("\n" + "=" * 100); print("Q3 -- TRUE CHAMPION x2_s3fast24 on NOV 2026 (engine run)"); print("=" * 100)
    import lab_spot_engine_unleashed as U
    d = U.spot_run("spot_base", "NOV26")
    d = d.sort_values("entry_time")
    cash = 100.0
    print(f"trades: {len(d)}")
    for t in d.itertuples():
        cash += t.net_pnl
        print(f"{str(t.entry_time)[:16]} {t.symbol:11} entry={t.entry_price:.6g} stop={t.stop_price:.6g} "
              f"exit={str(t.exit_time)[:16]} @{t.exit_price:.6g} R={t.R:+6.2f} pnl={t.pnl:+7.2f} cum=${cash:7.2f} [{t.exit_reason}]")
    w = (d.net_pnl > 0).mean() * 100 if len(d) else 0
    eq = 100 + d.sort_values("exit_time").net_pnl.cumsum(); dd = ((eq.cummax() - eq) / eq.cummax()).max() * 100 if len(d) else 0
    print(f"NOV26 x2 champion: net=${d.net_pnl.sum():+.2f} final=${cash:.2f} WR={w:.1f}% DD={dd:.1f}% n={len(d)}")
