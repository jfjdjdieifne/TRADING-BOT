#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""data_audit.py -- per-symbol candle audit, separate columns (spec 0.6):
first candle, last candle, bars, expected bars (span/5m + 1 between the
first and last PRESENT candle), gaps > 3 bars, largest gap, zero-volume
candles. Audits BOTH data stores: binance_5m_v60/*.parquet (preferred,
v60 spec 0.5) and the legacy binance_5m/*.csv.gz. Gap policy is frozen:
gaps are DELETED, never interpolated -- this script only reports."""
from __future__ import annotations
import sys
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data"


def _stats(sym, t, v):
    t = t.sort_values().reset_index(drop=True)
    diffs = t.diff().dt.total_seconds().div(300)
    expected = int((t.iloc[-1] - t.iloc[0]).total_seconds() // 300) + 1
    return dict(symbol=sym, first=str(t.iloc[0]), last=str(t.iloc[-1]),
                bars=len(t), expected_bars=expected,
                missing_inside_span=expected - len(t),
                gaps_gt3=int((diffs > 3).sum()),
                max_gap_bars=int(diffs.max()) if len(diffs) else 0,
                zero_vol=int((v == 0).sum()))


def audit_parquet(sym_dir_file):
    d = pd.read_parquet(sym_dir_file, columns=["Datetime", "Volume"])
    return _stats(sym_dir_file.stem, pd.to_datetime(d.Datetime, utc=True), d.Volume)


def audit_gz(sym_dir):
    fs = sorted(sym_dir.glob("*.csv.gz"))
    if not fs:
        return None
    ts, vol = [], []
    for f in fs:
        d = pd.read_csv(f, usecols=["Datetime", "Volume"])
        ts.append(pd.to_datetime(d.Datetime, utc=True)); vol.append(d.Volume)
    return _stats(sym_dir.name, pd.concat(ts), pd.concat(vol))


if __name__ == "__main__":
    pd.set_option("display.width", 250)
    pq = DATA / "binance_5m_v60"
    if pq.exists() and list(pq.glob("*.parquet")):
        rows = [audit_parquet(f) for f in sorted(pq.glob("*.parquet"))]
        print("== binance_5m_v60 (parquet) ==")
    else:
        rows = [r for d in sorted((DATA / "binance_5m").iterdir()) if d.is_dir() for r in [audit_gz(d)] if r]
        print("== legacy binance_5m (csv.gz) -- parquet store EMPTY ==")
    df = pd.DataFrame(rows)
    print(df.to_string(index=False))
    print(f"\nsymbols={len(df)} total_bars={df.bars.sum()} total_gaps_gt3={df.gaps_gt3.sum()}")
