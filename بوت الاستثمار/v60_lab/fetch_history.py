#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fetch_history.py -- OWNER-RUN LOCALLY (sandbox has no Binance route).

Spec 0.5 (frozen):
  * base 8 coins : 2019-01 -> 2022-12
  * 14 candidates: 2021-01 -> 2026-11
  * unified format: ONE parquet per symbol at
        data/binance_5m_v60/<SYM>_5m.parquet
    columns Datetime (UTC, millisecond), Open, High, Low, Close,
    Volume, QuoteVolume. Microsecond source stamps are converted to
    milliseconds automatically (magnitude detection).
  * NO interpolation ever. A 404 month (pre-listing) is skipped and
    logged; the first real candle per symbol is recorded in
    v60_lab/listing_first_candle.json.
Existing data/binance_5m/*.csv.gz files are NOT touched.

Requires: pandas, pyarrow.  Usage: python fetch_history.py
"""
from __future__ import annotations
import io
import json
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "data" / "binance_5m_v60"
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


def to_ms(series):
    """Binance stamps arrive in ms (old) or us (new). Auto-convert to ms."""
    v = series.astype("int64")
    return (v // 1000).where(v > 10**14, v)


def fetch_symbol(sym, a, b, log):
    frames, skipped = [], []
    for mon in months(a, b):
        try:
            with urllib.request.urlopen(URL.format(s=sym, m=mon), timeout=30) as r:
                blob = r.read()
        except Exception:
            skipped.append(mon)                      # 404 pre-listing: skip, log
            continue
        z = zipfile.ZipFile(io.BytesIO(blob))
        raw = pd.read_csv(io.BytesIO(z.read(z.namelist()[0])), header=None)
        if str(raw.iloc[0, 0]).lower().startswith("open"):
            raw = raw.iloc[1:].reset_index(drop=True)
        frames.append(pd.DataFrame({
            "Datetime": pd.to_datetime(to_ms(raw[0]), unit="ms", utc=True),
            "Open": raw[1].astype(float), "High": raw[2].astype(float),
            "Low": raw[3].astype(float), "Close": raw[4].astype(float),
            "Volume": raw[5].astype(float), "QuoteVolume": raw[7].astype(float)}))
    if not frames:
        log[sym] = {"first_candle": None, "skipped_months": skipped}
        return
    df = pd.concat(frames, ignore_index=True).drop_duplicates("Datetime").sort_values("Datetime")
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_parquet(OUT / f"{sym}_5m.parquet", index=False)
    log[sym] = {"first_candle": str(df.Datetime.iloc[0]), "last_candle": str(df.Datetime.iloc[-1]),
                "bars": int(len(df)), "skipped_months": skipped}
    print(sym, log[sym]["first_candle"], "->", log[sym]["last_candle"], len(df), "skipped:", len(skipped), flush=True)


if __name__ == "__main__":
    log = {}
    for s in BASE8:
        fetch_symbol(s, "2019-01", "2022-12", log)
    for s in CANDS:
        fetch_symbol(s, "2021-01", "2026-11", log)
    (HERE / "listing_first_candle.json").write_text(json.dumps(log, indent=1), encoding="utf-8")
    print("WROTE listing_first_candle.json -- now run data_audit.py then complete_universe.py")
