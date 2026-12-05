#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_v71_final_compare.py -- v70_sniper_turbo+A1 vs v70_trap_skipper_turbo+A1
(and both bases) on the 43m book + November 2026. A1 = wide anti-roundtrip
shield (+0.25R after +3R, +1.50R after +8R, armed at bar close, next bar).
Canonical streak isolation throughout. sniper_turbo executes traps at
1.0x/1.0% instead of 0.0x shadow."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lab_v67_shredder as L67
import lab_v70_sniper as L70
import lab_v71_pareto_runner as P

FC = 0.0004


def simulate(book, system, arch=None):
    caps = L70.CAPS70[system]
    rmap = {t.Index: P.arch_R(t, arch) for t in book.itertuples()} if arch else {}
    cash = 100.0; pocket = 0.0; peak = 100.0; maxdd = 0.0; streak = 0; pk = None
    ex = wins = 0; monthly = {}; lose_run = max_lose = 0; fired = 0; shadow_n = 0
    for t in book.itertuples():
        ym = str(t.exit_time)[:7]
        if pk is not None and ym != pk:
            wd = max(0.0, cash - 100.0); pocket += wd; cash -= wd; peak = max(100.0, peak - wd)
        pk = ym
        g, sc = L70.grade69(t, streak, system)
        if system in L70.SHADOW_SYSTEMS and g in L70.SKIP_SET:
            shadow_n += 1
        else:
            lev, cap = caps[g]
            unit = float(t.net_pnl) / float(t.notional) if float(t.notional) > 0 else 0.0
            notional = min(cash * lev / (1 + lev * FC), cash * cap / max(float(t.risk_pct) / 100 + 2 * FC, 1e-9))
            pnl = notional * unit
            if arch and abs(float(t.R)) > 0.05:
                nr = rmap[t.Index]
                if abs(nr - float(t.R)) > 0.01: fired += 1
                pnl = pnl * nr / float(t.R)
            cash += pnl; ex += 1; wins += 1 if pnl > 0 else 0
            lose_run = lose_run + 1 if pnl <= 0 else 0; max_lose = max(max_lose, lose_run)
            monthly[ym] = monthly.get(ym, 0) + pnl
            peak = max(peak, cash); maxdd = max(maxdd, (peak - cash) / peak if peak else 0)
        streak = streak + 1 if float(t.R) <= -0.5 else 0
    return {"wealth": round(pocket + cash, 2), "dd": round(maxdd * 100, 1), "exec": ex,
            "shadow": shadow_n, "wr": round(wins / ex * 100, 1) if ex else 0,
            "streak": max_lose, "months": f"{sum(1 for v in monthly.values() if v>0)}/{len(monthly)}",
            "fired": fired}


if __name__ == "__main__":
    book = L67.with_streak(L67.load_book(L67.RES / "v65_champion43_book.csv")).reset_index(drop=True)
    combos = [("v70_sniper_turbo", None), ("v70_sniper_turbo+A1", "A1"),
              ("v70_trap_skipper_turbo", None), ("v70_trap_skipper_turbo+A1", "A1")]
    print("=== BOOK 43m ($100 salary) ===")
    for system, arch in combos:
        base_sys = system.replace("+A1", "")
        r = simulate(book, base_sys, arch)
        print(f"  {system:28} wealth={r['wealth']:9.2f} DD={r['dd']:4.1f}% WR={r['wr']:5.1f} exec={r['exec']:4} "
              f"shadow={r['shadow']:3} streak={r['streak']} months={r['months']} A1fired={r['fired']}")
    seg = L67.segment_book("NOV26")
    seg = L67.with_streak(seg).reset_index(drop=True)
    print("\n=== NOVEMBER 2026 ===")
    for system, arch in combos:
        base_sys = system.replace("+A1", "")
        r = simulate(seg, base_sys, arch)
        print(f"  {system:28} net={r['wealth']-100:+8.2f} WR={r['wr']:5.1f} exec={r['exec']:3} shadow={r['shadow']} A1fired={r['fired']}")
