#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§3.6 adverse selection re-run on RB (books only, NO engine run, NO decision).

Filled under RB = trades in the RB book (through_1bp, slip2, fee10).
Missed under RB = trades in the touch book (same config, touch, slip0)
whose (symbol, entry_time) never appears in the RB book — the limit
orders RB's stricter fill rejected. Difference in mean R, bootstrap
CI with 10,000 resamples (document §3.6). B_open only: it is the only
decision window with both preserved books. Diagnostic only.
"""
from __future__ import annotations
import sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
RES = HERE.parent / "results" / "v60"
B = RES / "phase24b"


def R(df):
    return df["R_multiple"] if "R_multiple" in df else df["R"]


def main():
    rb = pd.read_csv(B / "x2__B_open__through_1bp__s2__f10.0.csv")
    tc = pd.read_csv(B / "x2__B_open__touch__s0__f10.0.csv")
    key_rb = set(zip(rb.symbol, rb.entry_time.astype(str)))
    tc["in_rb"] = [(s, str(t)) in key_rb for s, t in zip(tc.symbol, tc.entry_time)]
    filled = R(rb).to_numpy(float)
    missed = R(tc[~tc.in_rb]).to_numpy(float)
    rng = np.random.default_rng(60)
    diffs = np.empty(10000)
    for i in range(10000):
        diffs[i] = (rng.choice(filled, len(filled), replace=True).mean()
                    - rng.choice(missed, len(missed), replace=True).mean())
    out = pd.DataFrame([{
        "window": "B_open", "fill": "through_1bp vs touch", "slip": "2 vs 0", "fee": 10,
        "n_filled_RB": len(filled), "n_missed_under_RB": len(missed),
        "avgR_filled": filled.mean(), "avgR_missed": missed.mean(),
        "diff_filled_minus_missed": filled.mean() - missed.mean(),
        "boot_CI95_lo": np.percentile(diffs, 2.5), "boot_CI95_hi": np.percentile(diffs, 97.5),
        "boot_resamples": 10000}])
    p = RES / "diag" / "sec36_adverse_RB.csv"
    out.to_csv(p, index=False)
    print(out.to_string(index=False)); print("WROTE", p)


if __name__ == "__main__":
    main()
