#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""data_audit.py -- per-symbol candle audit of data/binance_5m.
Prints: first/last candle, bars, gaps > 3 candles (15 min), largest
gap, zero-volume candles, coverage of the required 2019-2022 window.
Gap policy (pre-registered): gaps are DELETED, never interpolated --
this script only reports; it never modifies data."""
from __future__ import annotations
import sys
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data" / "binance_5m"
REQ_START, REQ_END = "2019-01-01", "2022-12-31 23:55"


def audit(sym_dir):
    fs = sorted(sym_dir.glob("*.csv.gz"))
    if not fs:
        return None
    ts, vol = [], []
    for f in fs:
        d = pd.read_csv(f, usecols=["Datetime", "Volume"])
        ts.append(pd.to_datetime(d.Datetime, utc=True))
        vol.append(d.Volume)
    t = pd.concat(ts).sort_values().reset_index(drop=True)
    v = pd.concat(vol).reset_index(drop=True)
    diffs = t.diff().dt.total_seconds().div(300)
    gaps = diffs[diffs > 3]
    in_req = (t >= REQ_START) & (t <= REQ_END)
    return dict(symbol=sym_dir.name, first=str(t.iloc[0]), last=str(t.iloc[-1]),
                bars=len(t), gaps_gt3=int(len(gaps)),
                max_gap_bars=int(diffs.max()) if len(diffs) else 0,
                zero_vol=int((v == 0).sum()),
                bars_2019_2022=int(in_req.sum()))


if __name__ == "__main__":
    rows = []
    for d in sorted(DATA.iterdir()):
        if d.is_dir():
            r = audit(d)
            if r:
                rows.append(r)
    df = pd.DataFrame(rows)
    pd.set_option("display.width", 200)
    print(df.to_string(index=False))
    print(f"\nsymbols audited: {len(df)} | total bars: {df.bars.sum()} | "
          f"bars inside required 2019-2022 window: {df.bars_2019_2022.sum()}")
