#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generic checkpointed cell runner for the final v60 program.
One run = one CSV in results/v60/cells/<tag>.csv; existing = skipped.
Usage: run_cell.py --tag T --window IS --fill through_1bp --slip 2
  [--fee 10] [--c1a 3.0:0.5] [--e1 0.2] [--globals '{"SLOTS":2}']
  [--data expanded14] [--unseal] [--symbols DOTUSDT,...]"""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import engine_v60 as E
import metrics_v60 as M

OUT = ROOT / "results" / "v60" / "cells"
LEGACY = ROOT / "data" / "binance_5m"
import os
PARQUET = Path(os.environ.get("V60_PARQUET_DIR",
                              ROOT / "data" / "binance_5m_v60"))
BASE8 = ["BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT", "ADAUSDT",
         "AVAXUSDT", "LINKUSDT"]
ELIGIBLE6 = ["DOTUSDT", "NEARUSDT", "ATOMUSDT", "LTCUSDT", "ETCUSDT", "FILUSDT"]
WIN = dict(M.WINDOWS)

_cache = {}


def parquet_dict(symbols, a, b):
    key = (tuple(symbols), a, b)
    if key not in _cache:
        d = {}
        for s in symbols:
            df = pd.read_parquet(PARQUET / f"{s}_5m.parquet")
            df = df.rename(columns={"open": "Open", "high": "High", "low": "Low",
                                    "close": "Close", "volume": "Volume"})
            df["Datetime"] = pd.to_datetime(df.Datetime).dt.tz_localize(None)
            df = df[(df.Datetime >= a) & (df.Datetime <= b)]
            d[f"{s}_5m"] = df.reset_index(drop=True)
        _cache[key] = d
    return _cache[key]


def legacy_dict(symbols, a, b):
    key = ("legacy", tuple(symbols), a, b)
    if key not in _cache:
        d = {}
        for s in symbols:
            fs = sorted((LEGACY / f"{s}_5m").glob("*.csv.gz"))
            df = pd.concat([pd.read_csv(f) for f in fs], ignore_index=True)
            df["Datetime"] = pd.to_datetime(df.Datetime)
            df = df[(df.Datetime >= a) & (df.Datetime <= b)]
            d[f"{s}_5m"] = df.reset_index(drop=True)
        _cache[key] = d
    return _cache[key]


def data_for(window, data_kind):
    a, b = WIN[window]
    warm = str(pd.Timestamp(a) - pd.Timedelta(days=70))[:10]
    end = str(pd.Timestamp(b) + pd.Timedelta(days=2))[:10]
    if data_kind == "expanded14":
        syms = BASE8 + ELIGIBLE6
        d = {}
        d.update(legacy_dict(BASE8, warm, end))
        d.update(parquet_dict(ELIGIBLE6, warm, end))
        return d
    if window in ("B_open", "B_sealed"):
        return parquet_dict(BASE8, warm, end)
    return LEGACY


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--window", required=True)
    ap.add_argument("--fill", default="through_1bp")
    ap.add_argument("--slip", type=float, default=2)
    ap.add_argument("--fee", type=float, default=10)
    ap.add_argument("--c1a", default="")
    ap.add_argument("--e1", type=float, default=0)
    ap.add_argument("--globals", default="{}")
    ap.add_argument("--data", default="base8")
    ap.add_argument("--unseal", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    ck = OUT / f"{a.tag}.csv"
    meta = dict(tag=a.tag, window=a.window, fill_model=a.fill,
                slippage_bps=a.slip, fee_bps=a.fee, c1a=a.c1a, e1=a.e1,
                globals=a.globals, data=a.data)
    if ck.exists():
        tr = pd.read_csv(ck)
        print("SKIP " + json.dumps({**meta, **M.book_metrics(tr, a.window)}), flush=True)
        return
    cfg = dict(E.CONFIG_X2_S3FAST24)
    cfg.update(fill_model=a.fill, slippage_bps=a.slip, fee_bps=a.fee)
    if a.fill == "through_tick":
        tk = json.loads((ROOT / "results/v60/phase24b/ticks_base8.json").read_text())
        cfg["fill_tick"] = tk
    if a.c1a:
        t, f = a.c1a.split(":")
        cfg["c1a"] = {"trigger": float(t), "floor": float(f)}
    if a.e1:
        cfg["e1_k"] = a.e1
    extra = json.loads(a.globals)
    if extra:
        g = dict(cfg["engine_globals"]); g.update(extra); cfg["engine_globals"] = g
    if a.unseal:
        cfg["unseal_B"] = True
    t0, t1 = WIN[a.window]
    print(f"RUN {a.tag} ...", flush=True)
    tr = E.run(cfg, data_for(a.window, a.data), t0, t1)
    tr.to_csv(ck, index=False)
    m = {**meta, **M.book_metrics(tr, a.window)}
    with open(OUT / "metrics_log.csv", "a") as fh:
        fh.write(json.dumps(m) + "\n")
    print("DONE " + json.dumps(m), flush=True)


if __name__ == "__main__":
    main()
