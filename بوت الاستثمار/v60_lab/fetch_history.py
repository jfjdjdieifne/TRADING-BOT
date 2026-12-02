#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fetch_history.py -- v60 data fetch (runs on GitHub Actions; the
sandbox has no Binance route). Frozen spec:
  * base 8 coins : 2019-01 -> 2022-12 (complete months, monthly zips)
  * 14 candidates: 2021-01 -> 2026-11 (monthly zips; if the end month is
    the CURRENT month, its days come from daily zips instead)
  * output: ONE parquet per symbol, data/binance_5m_v60/<SYM>_5m.parquet
    columns: Datetime (UTC, millisecond) + open/high/low/close/volume
    as float32 ONLY, zstd compression (target < 15MB per symbol).
  * microsecond source stamps (16 digits) are converted to ms; a
    header row, when present, is skipped.
  * NO interpolation. 404 (pre-listing) = skip + log; first real candle
    per symbol -> v60_lab/listing_first_candle.json.
  * sidecar v60_lab/fetch_stats.json: per candidate, average daily
    QUOTE volume of 2023-01 computed from the raw klines at fetch time
    (needed by the frozen eligibility criterion; the parquet itself
    stores base volume only). No returns are computed anywhere.
Existing data/binance_5m/*.csv.gz files are NOT touched.
"""
from __future__ import annotations
import io
import json
import urllib.request
import zipfile
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "data" / "binance_5m_v60"
BASE8 = ["BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT", "ADAUSDT", "AVAXUSDT", "LINKUSDT"]
CANDS = ["DOTUSDT", "NEARUSDT", "ATOMUSDT", "LTCUSDT", "BCHUSDT", "ETCUSDT", "XLMUSDT",
         "ALGOUSDT", "HBARUSDT", "FILUSDT", "INJUSDT", "OPUSDT", "ARBUSDT", "APTUSDT"]
MURL = "https://data.binance.vision/data/spot/monthly/klines/{s}/5m/{s}-5m-{m}.zip"
DURL = "https://data.binance.vision/data/spot/daily/klines/{s}/5m/{s}-5m-{d}.zip"


def months(a, b):
    y, m = int(a[:4]), int(a[5:7])
    y1, m1 = int(b[:4]), int(b[5:7])
    while (y, m) <= (y1, m1):
        yield f"{y:04d}-{m:02d}"
        m += 1
        if m == 13:
            y, m = y + 1, 1


def read_kline_zip(blob):
    z = zipfile.ZipFile(io.BytesIO(blob))
    raw = pd.read_csv(io.BytesIO(z.read(z.namelist()[0])), header=None)
    if str(raw.iloc[0, 0]).lower().startswith("open"):
        raw = raw.iloc[1:].reset_index(drop=True)     # header row skipped
    ts = raw[0].astype("int64")
    ts = (ts // 1000).where(ts > 10**14, ts)          # us (16 digits) -> ms
    return pd.DataFrame({
        "Datetime": pd.to_datetime(ts, unit="ms", utc=True),
        "open": raw[1].astype("float32"), "high": raw[2].astype("float32"),
        "low": raw[3].astype("float32"), "close": raw[4].astype("float32"),
        "volume": raw[5].astype("float32"), "_qv": raw[7].astype("float64")})


def get(url):
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            return r.read()
    except Exception:
        return None                                   # 404: skip + log


def fetch_symbol(sym, a, b, log, stats):
    today = date.today()
    frames, skipped = [], []
    for mon in months(a, b):
        y, m = int(mon[:4]), int(mon[5:7])
        is_current = (y, m) == (today.year, today.month)
        if not is_current:
            blob = get(MURL.format(s=sym, m=mon))
            if blob is None:
                skipped.append(mon); continue
            frames.append(read_kline_zip(blob))
        else:                                          # current month: daily zips
            d = date(y, m, 1)
            while d < today:
                blob = get(DURL.format(s=sym, d=d.isoformat()))
                if blob is not None:
                    frames.append(read_kline_zip(blob))
                d += timedelta(days=1)
    if not frames:
        log[sym] = {"first_candle": None, "skipped_months": skipped}
        return
    df = pd.concat(frames, ignore_index=True).drop_duplicates("Datetime").sort_values("Datetime")
    jan = df[(df.Datetime >= "2023-01-01") & (df.Datetime < "2023-02-01")]
    if len(jan):
        stats[sym] = {"avg_daily_quote_volume_2023_01":
                      float(jan.set_index("Datetime")["_qv"].resample("1D").sum().mean())}
    out = df.drop(columns=["_qv"])
    OUT.mkdir(parents=True, exist_ok=True)
    out.to_parquet(OUT / f"{sym}_5m.parquet", index=False, compression="zstd")
    log[sym] = {"first_candle": str(df.Datetime.iloc[0]), "last_candle": str(df.Datetime.iloc[-1]),
                "bars": int(len(df)), "skipped_months": skipped}
    print(sym, log[sym]["first_candle"], "->", log[sym]["last_candle"], len(df),
          "skipped:", len(skipped), flush=True)


if __name__ == "__main__":
    log, stats = {}, {}
    for s in BASE8:
        fetch_symbol(s, "2019-01", "2022-12", log, stats)
    for s in CANDS:
        fetch_symbol(s, "2021-01", "2026-11", log, stats)
    # OOS_D (phase 2.4d, registered in results/v60/OOS_D_REGISTRATION.md
    # BEFORE any run): collapsed/delisted USDT pairs, behaviour-not-profit.
    for s in ["LUNAUSDT", "FTTUSDT", "SRMUSDT"]:
        fetch_symbol(s, "2019-01", "2026-11", log, stats)
    (HERE / "listing_first_candle.json").write_text(json.dumps(log, indent=1), encoding="utf-8")
    (HERE / "fetch_stats.json").write_text(json.dumps(stats, indent=1), encoding="utf-8")
    print("WROTE listing_first_candle.json + fetch_stats.json")
