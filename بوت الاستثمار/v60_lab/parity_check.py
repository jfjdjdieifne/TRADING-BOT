#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""parity_check.py -- spec 1.0/1.6: run() with CONFIG_X2_S3FAST24 on the
five reference windows and diff TRADE BY TRADE (symbol, entry_time,
exit_time, exit_reason) against the preserved v58 books. Every
difference is listed, never summarised away. Slow (engine runs);
checkpoints per window in results/v60/parity/."""
from __future__ import annotations
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import engine_v60 as E

DATA = HERE.parent / "data" / "binance_5m"
OUT = HERE.parent / "results" / "v60" / "parity"
KEY = ["symbol", "entry_time", "exit_time", "exit_reason"]


def norm(d):
    d = d.copy()
    for c in ("entry_time", "exit_time"):
        d[c] = pd.to_datetime(d[c], utc=True, format="mixed").dt.strftime("%Y-%m-%d %H:%M:%S")
    return d.sort_values(KEY).reset_index(drop=True)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    total_diff = 0
    for w, (a, b) in E.WINDOWS_REF.items():
        ck = OUT / f"run__{w}.csv"
        if ck.exists():
            new = pd.read_csv(ck)
        else:
            new = E.run(E.CONFIG_X2_S3FAST24, DATA, a, b)
            new.to_csv(ck, index=False)
        ref = pd.read_csv(HERE.parent / "results" / "v58_engine" / f"x2_s3_fast24__{w}__0.csv")
        n, r = norm(new), norm(ref)
        merged = n.merge(r, on=KEY, how="outer", indicator=True, suffixes=("_new", "_ref"))
        only_new = merged[merged._merge == "left_only"]
        only_ref = merged[merged._merge == "right_only"]
        total_diff += len(only_new) + len(only_ref)
        print(f"{w}: run={len(n)} ref={len(r)} only_in_run={len(only_new)} only_in_ref={len(only_ref)}", flush=True)
        if len(only_new):
            print("  ONLY IN RUN:\n" + only_new[KEY].head(20).to_string())
        if len(only_ref):
            print("  ONLY IN REF:\n" + only_ref[KEY].head(20).to_string())
        net_new = pd.to_numeric(new.net_pnl, errors="coerce").sum() if len(new) else 0.0
        print(f"  net_pnl run=${net_new:+.2f} ref=${pd.to_numeric(ref.net_pnl).sum():+.2f}", flush=True)
    print(f"TOTAL TRADE-LIST DIFFERENCES: {total_diff}")
