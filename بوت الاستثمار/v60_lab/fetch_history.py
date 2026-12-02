#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fetch_history.py -- OWNER-RUN LOCALLY (sandbox has no Binance route).

Downloads Binance Vision monthly 5m klines and writes them in the repo
format: data/binance_5m/<SYM>_5m/YYYY-MM.csv.gz with columns
Datetime,Open,High,Low,Close,Volume (UTC, bar-open stamps).

Coverage:
  * base 8 coins: 2019-01 .. 2022-12 (months before a coin's listing
    return 404 and are skipped -- never backfilled).
  * candidates: 2021-01 .. 2023-01 (enough to prove listing age > 12
    months and to compute 2023-01 average daily quote volume; full
    history for eligible coins: rerun with --full).

Usage:  python fetch_history.py [--full]
"""
from __future__ import annotations
import io
import sys
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data" / "binance_5m"
BASE8 = ["BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT", "ADAUSDT", "AVAXUSDT", "LINKUSDT"]
CANDS = ["DOTUSDT", "NEARUSDT", "ATOMUSDT", "LTCUSDT", "BCHUSDT", "ETCUSDT", "XLMUSDT",
         "ALGOUSDT", "HBARUSDT", "FILUSDT", "INJUSDT", "OPUSDT", "ARBUSDT", "APTUSDT"]
URL = "https://data.binance.vision/data/spot/monthly/klines/{s}/5m/{s}-5m-{m}.zip"


def months(a, b):
    y, m = int(a[:4]), int(a[5:7])
    y1, m1 = int(b[:4]), int(b[5:7])
    while (y, m) <= (y1, m1):
        yield f"{y:04d}-{m:02d}"
        m += 1
        if m == 13:
            y, m = y + 1, 1


def fetch_month(sym, mon):
    out = DATA / f"{sym}_5m" / f"{mon}.csv.gz"
    if out.exists():
        return "exists"
    try:
        with urllib.request.urlopen(URL.format(s=sym, m=mon), timeout=30) as r:
            blob = r.read()
    except Exception as e:
        return f"skip({type(e).__name__})"          # 404 pre-listing or offline
    z = zipfile.ZipFile(io.BytesIO(blob))
    raw = pd.read_csv(io.BytesIO(z.read(z.namelist()[0])), header=None)
    if str(raw.iloc[0, 0]).lower().startswith("open"):
        raw = raw.iloc[1:].reset_index(drop=True)
    df = pd.DataFrame({
        "Datetime": pd.to_datetime(raw[0].astype("int64"), unit="ms", utc=True),
        "Open": raw[1].astype(float), "High": raw[2].astype(float),
        "Low": raw[3].astype(float), "Close": raw[4].astype(float),
        "Volume": raw[5].astype(float)})
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False, compression="gzip")
    return f"ok({len(df)})"


if __name__ == "__main__":
    full = "--full" in sys.argv
    plan = [(s, "2019-01", "2022-12") for s in BASE8]
    plan += [(s, "2021-01", "2026-11" if full else "2023-01") for s in CANDS]
    for sym, a, b in plan:
        stats = {}
        for mon in months(a, b):
            k = fetch_month(sym, mon).split("(")[0]
            stats[k] = stats.get(k, 0) + 1
        print(sym, stats, flush=True)
    print("FINISHED. Now run: python data_audit.py")
