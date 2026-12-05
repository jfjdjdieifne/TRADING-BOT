#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_causality.py -- mandatory causality test (spec 1.2).
Run the engine on the full window, then on data truncated at T.
Every trade CLOSED before T must be byte-identical. Any difference =
lookahead = STOP. Uses a short window so it finishes in minutes; the
same test on longer windows is a superset, not a different test.
Run: python tests/test_causality.py [t0] [t1] [T]"""
from __future__ import annotations
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import engine_v60 as E

DATA = HERE.parent.parent / "data" / "binance_5m"
KEY = ["symbol", "entry_time", "exit_time", "exit_reason"]


def load(t0, t1):
    data = {}
    warm = (pd.Timestamp(t0) - pd.Timedelta(days=75)).strftime("%Y-%m")
    for d in sorted(DATA.iterdir()):
        fs = [f for f in sorted(d.glob("*.csv.gz")) if warm <= f.name.replace(".csv.gz", "") <= t1[:7]]
        if not fs:
            continue
        df = pd.concat([pd.read_csv(f, parse_dates=["Datetime"]) for f in fs], ignore_index=True)
        data[d.name.replace("_5m", "")] = df
    return data


if __name__ == "__main__":
    t0 = sys.argv[1] if len(sys.argv) > 1 else "2024-11-01"
    t1 = sys.argv[2] if len(sys.argv) > 2 else "2024-11-30"
    T = sys.argv[3] if len(sys.argv) > 3 else "2024-11-20"
    data = load(t0, t1)
    full = E.run(E.CONFIG_X2_S3FAST24, data, t0, t1)
    trunc_data = {s: df[df.Datetime < T].copy() for s, df in data.items()}
    part = E.run(E.CONFIG_X2_S3FAST24, trunc_data, t0, t1)
    a = full[pd.to_datetime(full.exit_time, utc=True, format="mixed") < T].sort_values(KEY).reset_index(drop=True)
    b = part[pd.to_datetime(part.exit_time, utc=True, format="mixed") < T].sort_values(KEY).reset_index(drop=True)
    cols = KEY + ["entry_price", "exit_price", "net_pnl"]
    same = len(a) == len(b) and a[cols].astype(str).equals(b[cols].astype(str))
    print(f"full trades={len(full)} truncated trades={len(part)} closed-before-T: full={len(a)} trunc={len(b)} IDENTICAL={same}")
    if not same:
        print(a[cols].to_string()); print(b[cols].to_string())
        sys.exit(1)
    print("CAUSALITY OK")
