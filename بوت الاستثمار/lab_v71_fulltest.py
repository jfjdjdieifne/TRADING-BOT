#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_v71_fulltest.py -- FULL fresh 43-month retest of the adopted v71
(v71_sniper_shield = v70_sniper_turbo + A1 wide shield) vs its parents:
salary + weekly40 plans x $100/$300/$500, 5 gap segments, monthly tape.
Canonical streak isolation; A1 armed at bar close, live from next bar."""
import sys, json
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lab_v67_shredder as L67
import lab_v70_sniper as L70
import lab_v71_pareto_runner as P

FC = 0.0004
SYS = {"v71_sniper_shield": ("v70_sniper_turbo", "A1"),
       "v71_skipper_shield": ("v70_trap_skipper_turbo", "A1"),
       "v70_sniper_turbo": ("v70_sniper_turbo", None),
       "v70_trap_skipper_turbo": ("v70_trap_skipper_turbo", None)}


def simulate(book, system, arch, cap0=100.0, plan="salary"):
    caps = L70.CAPS70[system]
    rmap = {t.Index: P.arch_R(t, arch) for t in book.itertuples()} if arch else {}
    cash = cap0; pocket = 0.0; peak = cap0; maxdd = 0.0; streak = 0; pk = None
    pstart = cap0; ex = wins = 0; monthly = {}; lose_run = max_lose = 0; fired = 0; shadow_n = 0
    grade_pnl = {}
    for t in book.itertuples():
        ym = str(t.exit_time)[:7]; wk = t.exit_time.strftime("%G-W%V")
        key = ym if plan == "salary" else wk
        if pk is not None and key != pk:
            wd = max(0.0, cash - cap0) if plan == "salary" else 0.40 * max(0.0, cash - pstart)
            pocket += wd; cash -= wd; peak = max(cap0, peak - wd); pstart = cash
        pk = key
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
            grade_pnl[g] = grade_pnl.get(g, 0) + pnl
            peak = max(peak, cash); maxdd = max(maxdd, (peak - cash) / peak if peak else 0)
        streak = streak + 1 if float(t.R) <= -0.5 else 0
    return {"wealth": round(pocket + cash, 2), "pocket": round(pocket, 2),
            "dd": round(maxdd * 100, 1), "exec": ex, "shadow": shadow_n,
            "wr": round(wins / ex * 100, 1) if ex else 0, "streak": max_lose,
            "months": f"{sum(1 for v in monthly.values() if v>0)}/{len(monthly)}",
            "fired": fired, "monthly": {k: round(v, 2) for k, v in monthly.items()},
            "grade_pnl": {k: round(v, 2) for k, v in sorted(grade_pnl.items(), key=lambda x: -x[1])}}


if __name__ == "__main__":
    book = L67.with_streak(L67.load_book(L67.RES / "v65_champion43_book.csv")).reset_index(drop=True)
    out = {}
    print("=== 43m FULL RETEST — salary plan ===")
    for label, (sysname, arch) in SYS.items():
        r = simulate(book, sysname, arch, 100.0, "salary"); out[f"{label}_salary100"] = r
        print(f"  {label:26} wealth={r['wealth']:9.2f} pocket={r['pocket']:9.2f} DD={r['dd']:4.1f}% WR={r['wr']:5.1f} "
              f"exec={r['exec']:4} shadow={r['shadow']:3} streak={r['streak']} months={r['months']} A1fired={r['fired']}")
    print("\n=== capitals x plans (v71_sniper_shield) ===")
    for plan in ("salary", "weekly40"):
        for cap in (100.0, 300.0, 500.0):
            r = simulate(book, "v70_sniper_turbo", "A1", cap, plan)
            print(f"  {plan:9} ${int(cap):4}: wealth={r['wealth']:14.2f} DD={r['dd']:4.1f}% WR={r['wr']:.1f} months={r['months']}")
    print("\n=== segments (salary $100 net) ===")
    for name, wins_ in [("OOS23", ["OOS23"]), ("OOS24", ["OOS24"]), ("NOV26", ["NOV26"]),
                        ("BTC22A", ["BTC22"]), ("BTC22B", ["BTC22B"])]:
        seg = L67.with_streak(pd.concat([L67.segment_book(w) for w in wins_], ignore_index=True)).reset_index(drop=True)
        cells = []
        for label in ("v71_sniper_shield", "v70_sniper_turbo", "v70_trap_skipper_turbo"):
            s, a = SYS[label]; r = simulate(seg, s, a)
            cells.append(f"{label.replace('v70_','').replace('v71_','')}:{r['wealth']-100:+7.2f}/WR{r['wr']:.0f}")
        print(f"  {name:7} " + " | ".join(cells))
    print("\n=== v71_sniper_shield monthly tape ($100 salary) ===")
    m = out["v71_sniper_shield_salary100"]["monthly"]
    items = list(m.items())
    for i in range(0, len(items), 6):
        print("  " + "  ".join(f"{k}:{v:+7.2f}" for k, v in items[i:i + 6]))
    print("\n=== grade pnl (v71_sniper_shield $100) ===")
    print("  " + json.dumps(out["v71_sniper_shield_salary100"]["grade_pnl"], ensure_ascii=False))
    (HERE / "results" / "v71_fulltest.json").write_text(json.dumps(out, indent=1, ensure_ascii=False, default=str))
    print("\nsaved results/v71_fulltest.json")
