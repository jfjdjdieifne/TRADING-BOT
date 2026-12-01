#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_v71_nov26_compare.py -- November 2026 trade-by-trade: BASE
v70_trap_skipper_turbo vs A1 wide anti-roundtrip shield (canonical
streak isolation). Prints every trade with peak MFE and both outcomes."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lab_v67_shredder as L67
import lab_v70_sniper as L70
import lab_v71_pareto_runner as P

CAPS = L70.CAPS70["v70_trap_skipper_turbo"]
FC = 0.0004


def peak_mfe(tr):
    w = P.walk(tr)
    if w is None: return np.nan
    return float(w[4].max())


def run(book):
    rows = []
    cashB = cashA = 100.0; streak = 0
    for t in book.itertuples():
        g = L70.classify_v70(float(t.risk_pct), int(t.score), streak)
        if g in L70.SKIP_SET:
            rows.append((t, g, "SHADOW", 0.0, 0.0, float(t.R)))
        else:
            lev, cap = CAPS[g]
            unit = float(t.net_pnl) / float(t.notional) if float(t.notional) > 0 else 0.0
            notional = min(cashB * lev / (1 + lev * FC), cashB * cap / max(float(t.risk_pct) / 100 + 2 * FC, 1e-9))
            pnlB = notional * unit
            rA = P.arch_R(t, "A1")
            pnlA = pnlB * rA / float(t.R) if abs(float(t.R)) > 0.05 else pnlB
            cashB += pnlB; cashA += pnlA
            rows.append((t, g, "EXEC", pnlB, pnlA, rA))
        streak = streak + 1 if float(t.R) <= -0.5 else 0
    return rows, cashB, cashA


if __name__ == "__main__":
    seg = P.prep(L67.segment_book("NOV26"))
    rows, cB, cA = run(seg)
    print(f"{'time UTC':17} {'sym':9} {'side':5} {'class':15} {'type':6} {'peakR':>6} {'BASE_R':>7} {'A1_R':>7} {'BASE_$':>8} {'A1_$':>8}")
    totB = totA = 0.0
    for t, g, typ, pB, pA, rA in rows:
        pm = peak_mfe(t)
        print(f"{str(t.entry_time)[:16]:17} {t.symbol.replace('_5m',''):9} {t.side:5} {g:15} {typ:6} "
              f"{pm:6.1f} {float(t.R):+7.2f} {rA:+7.2f} {pB:+8.2f} {pA:+8.2f}")
        totB += pB; totA += pA
    ex = [r for r in rows if r[2] == "EXEC"]
    print(f"\nEXECUTED {len(ex)} | BASE net {totB:+.2f} (cash {cB:.2f}) | A1 net {totA:+.2f} (cash {cA:.2f})")
    print(f"BASE WR {(sum(1 for r in ex if r[3]>0)/len(ex)*100):.1f}% | A1 WR {(sum(1 for r in ex if r[4]>0)/len(ex)*100):.1f}%")
    fired = [r for r in ex if abs(r[5] - float(r[0].R)) > 0.01]
    print(f"A1 shield fired on {len(fired)} trades:")
    for t, g, typ, pB, pA, rA in fired:
        print(f"  {str(t.entry_time)[:16]} {t.symbol.replace('_5m','')} {t.side} {g}: BASE {float(t.R):+.2f}R ({pB:+.2f}$) -> A1 {rA:+.2f}R ({pA:+.2f}$)")
