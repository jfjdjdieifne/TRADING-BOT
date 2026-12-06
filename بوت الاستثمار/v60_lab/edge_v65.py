#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""edge_v65.py -- V65 DM1 dual momentum (registered in trials.csv).
Repairs V64 XSM1's fatal 70% drawdowns with canonical, non-fitted
principles only (Antonacci dual momentum; equal-risk inverse-vol
weights; daily risk check instead of monthly):
  * monthly rebalance (signal at month-end close, execute next day close)
  * candidates: trailing 90d return > 0 AND close > 100d SMA (absolute)
  * top-3 by 90d return (relative), weights ~ 1/vol20, cap 50% each
  * daily: a held coin closing below its 100d SMA is sold next day;
    proceeds stay cash until the next monthly rebalance
  * long-only spot, fee 10bp + slip 2bp on turnover, start $100
Usage: edge_v65.py <IS|B_open|OOS_C>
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

OUT = ROOT / "results" / "v65"
FEE, SLIP = 0.0010, 0.0002


def daily_close(sym, window):
    df = load_5m(sym, window)
    return df.set_index("Datetime").Close.resample("1D").last().dropna()


def weights_for(cands, vol):
    if not cands:
        return {}
    iv = {s: 1.0 / vol[s] for s in cands if vol[s] > 0}
    tot = sum(iv.values())
    w = {s: v / tot for s, v in iv.items()}
    for _ in range(3):                       # cap 50%, redistribute
        over = {s: x - 0.5 for s, x in w.items() if x > 0.5}
        if not over:
            break
        excess = sum(over.values())
        for s in over:
            w[s] = 0.5
        rest = [s for s in w if w[s] < 0.5]
        rt = sum(w[s] for s in rest)
        if rt <= 0:
            break
        for s in rest:
            w[s] += excess * w[s] / rt
    return w


def main():
    window = sys.argv[1]
    variant = sys.argv[2] if len(sys.argv) > 2 else "dm1"
    t0, t1 = WINDOWS[window]
    px = pd.DataFrame({s: daily_close(s, window) for s in BASE8}).sort_index()
    px = px[px.index >= pd.Timestamp(t0) - pd.Timedelta(days=220)]
    ret90 = px.pct_change(90)
    sma100 = px.rolling(100).mean()
    vol20 = px.pct_change().rolling(20).std()
    basket_ret = px.pct_change().mean(axis=1)
    basket_vol = basket_ret.rolling(20).std()
    basket_vol_med = basket_vol.expanding(min_periods=250).median()
    month_ends = set(px.resample("ME").last().index)
    cash, hold = 100.0, {}                   # sym -> qty
    target_w = {}
    eq_rows, events = [], []
    days = px.index
    for i, d in enumerate(days):
        val = cash + sum(q * px.loc[d, s] for s, q in hold.items()
                         if s in px.columns and not np.isnan(px.loc[d, s]))
        if pd.Timestamp(t0) <= d <= pd.Timestamp(t1):
            eq_rows.append((d, val))
        if i + 1 >= len(days):
            break
        ex = px.iloc[i + 1]                  # execution: next day close
        # --- daily risk check -------------------------------------
        sell = [s for s in list(hold)
                if not np.isnan(sma100.loc[d, s]) and px.loc[d, s] < sma100.loc[d, s]]
        for s in sell:
            if np.isnan(ex[s]):
                continue
            proceeds = hold.pop(s) * ex[s] * (1 - SLIP) * (1 - FEE)
            cash += proceeds
            target_w.pop(s, None)
            events.append({"date": str(d), "event": f"DAILY_EXIT {s}"})
        # --- monthly rebalance ------------------------------------
        if d in month_ends:
            r = ret90.loc[d]
            cand = [s for s in BASE8
                    if not np.isnan(r[s]) and r[s] > 0
                    and not np.isnan(sma100.loc[d, s])
                    and px.loc[d, s] > sma100.loc[d, s]]
            cand = sorted(cand, key=lambda s: -r[s])[:3]
            target_w = weights_for(cand, {s: vol20.loc[d, s] for s in cand})
            if variant == "dm2":
                bv = basket_vol.loc[d]
                bm = basket_vol_med.loc[d]
                if not np.isnan(bv) and not np.isnan(bm) and bv > 0:
                    gross = min(1.0, bm / bv)
                    target_w = {s: w * gross for s, w in target_w.items()}
            val = cash + sum(q * ex[s] for s, q in hold.items()
                             if not np.isnan(ex[s]))
            new_hold, spent = {}, 0.0
            for s, w in target_w.items():
                if np.isnan(ex[s]):
                    continue
                new_hold[s] = (w * val) / (ex[s] * (1 + SLIP))
                spent += new_hold[s] * ex[s] * (1 + SLIP)
            churn = sum(abs(new_hold.get(s, 0) * ex[s] - hold.get(s, 0) * ex[s])
                        for s in set(new_hold) | set(hold)
                        if not np.isnan(ex[s]))
            cash = val - spent - churn * (FEE + SLIP)
            # buys also pay the fee inside churn accounting; settle:
            hold = new_hold
            events.append({"date": str(d), "event": "REBAL " + ",".join(cand),
                           "equity": round(val, 2)})
    eq = pd.Series(dict(eq_rows)).sort_index()
    eq = eq[eq.index <= pd.Timestamp(t1)]
    curve = eq.values
    dd = float(((np.maximum.accumulate(curve) - curve) / np.maximum.accumulate(curve)).max())
    final = float(curve[-1])
    cagr = (final / 100.0) ** (1 / YEARS[window]) - 1
    OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(events).to_csv(OUT / f"{variant}__{window}_events.csv", index=False)
    eq.to_csv(OUT / f"{variant}__{window}_equity.csv")
    print({"window": window, "final": round(final, 2),
           "Calmar": round(cagr / dd, 2) if dd > 0 else None,
           "maxDD_pct": round(dd * 100, 2), "events": len(events)}, flush=True)


if __name__ == "__main__":
    main()
