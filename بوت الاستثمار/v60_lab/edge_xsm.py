#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""edge_xsm.py -- V64 XSM1: cross-sectional momentum (registered).
Month-end: rank BASE8 by trailing 90d close return (causal), hold top-3
equal weight for the next month, long-only spot. Execution at the NEXT
day's close (signal close is never traded on), fee 10bp + slip 2bp on
turnover. Daily mark-to-market from $100. Usage: edge_xsm.py <window>.
"""
from __future__ import annotations
import sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from edge_v64 import load_5m, WINDOWS, YEARS, BASE8

OUT = ROOT / "results" / "v64"
FEE, SLIP = 0.0010, 0.0002


def daily_close(sym, window):
    df = load_5m(sym, window)
    d = df.set_index("Datetime").Close.resample("1D").last().dropna()
    return d


def main():
    window = sys.argv[1]
    t0, t1 = WINDOWS[window]
    px = pd.DataFrame({s: daily_close(s, window) for s in BASE8}).sort_index()
    px = px[px.index >= pd.Timestamp(t0) - pd.Timedelta(days=200)]
    ret90 = px.pct_change(90)
    basket = (px / px.iloc[0]).mean(axis=1)
    basket_sma = basket.rolling(200).mean()
    variant = sys.argv[2] if len(sys.argv) > 2 else "xsm1"
    opens_next = px.shift(-1)          # execution proxy: next day close
    cash, hold = 100.0, {}              # sym -> qty
    eq_rows, trades = [], []
    days = px.index
    month_ends = set(px.resample("ME").last().index)
    for i, d in enumerate(days):
        # mark to market
        val = cash + sum(q * px.loc[d, s] for s, q in hold.items()
                         if not np.isnan(px.loc[d, s]))
        if pd.Timestamp(t0) <= d <= pd.Timestamp(t1):
            eq_rows.append((d, val))
        if d in month_ends and i + 1 < len(days) and ret90.loc[d].notna().sum() >= 3:
            top = ret90.loc[d].nlargest(3).index.tolist()
            if variant == "xsm2" and not np.isnan(basket_sma.loc[d]) \
                    and basket.loc[d] < basket_sma.loc[d]:
                top = []          # Faber: risk-off, hold cash
            ex = opens_next.loc[d]      # next-day closes (execution)
            target_val = val / 3.0
            new_hold = {}
            churn = 0.0
            for s in set(list(hold) + top):
                cur_q = hold.get(s, 0.0)
                cur_v = cur_q * ex[s] if not np.isnan(ex[s]) else 0.0
                tgt_v = target_val if s in top else 0.0
                churn += abs(tgt_v - cur_v)
                if tgt_v > 0 and not np.isnan(ex[s]):
                    new_hold[s] = tgt_v / (ex[s] * (1 + SLIP))
            cost = churn * (FEE + SLIP)
            cash = val - sum(q * ex[s] for s, q in new_hold.items()) - cost
            hold = new_hold
            trades.append({"date": str(d), "hold": ",".join(top),
                           "turnover_cost": round(cost, 3), "equity": round(val, 2)})
    eq = pd.Series(dict(eq_rows)).sort_index()
    eq = eq[eq.index <= pd.Timestamp(t1)]
    curve = eq.values
    dd = float(((np.maximum.accumulate(curve) - curve) / np.maximum.accumulate(curve)).max())
    final = float(curve[-1])
    cagr = (final / 100.0) ** (1 / YEARS[window]) - 1
    OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(trades).to_csv(OUT / f"{variant}__{window}_rebalances.csv", index=False)
    print({"window": window, "final": round(final, 2),
           "Calmar": round(cagr / dd, 2) if dd > 0 else None,
           "maxDD_pct": round(dd * 100, 2), "rebalances": len(trades)}, flush=True)


if __name__ == "__main__":
    main()
