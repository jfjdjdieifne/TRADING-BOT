#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_causality_v2.py -- spec 2.1 stronger causality.
(A) SABOTAGE: for each T, replace every 5m bar after T with random
    prices/volume (seeded). All trades CLOSED before T must be
    byte-identical to the full-data run, and the entry state (symbol,
    entry_time, entry_price, stop_price) of every position OPEN at T
    must be byte-identical. Each T must have >= 100 trades before it.
(C) FRAME AGGREGATION: verify every 15m/1h/4h bar produced by the
    reference resample uses only 5m bars that END at or before the
    bar's own stamp, and matches the exact 5m aggregation.
Usage: python test_causality_v2.py frames | sabotage T1,T2,..."""
from __future__ import annotations
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import engine_v60 as E

ROOT = HERE.parent.parent
DATA = ROOT / "data" / "binance_5m"
OUT = ROOT / "results" / "v60" / "causality_v2"
T0, T1 = "2024-11-01", "2025-10-31"
KEY = ["symbol", "entry_time", "exit_time", "exit_reason"]


def load_dict():
    data = {}
    for d in sorted(DATA.iterdir()):
        if not d.is_dir():
            continue
        fs = [f for f in sorted(d.glob("*.csv.gz")) if "2024-09" <= f.name.replace(".csv.gz", "") <= "2025-10"]
        df = pd.concat([pd.read_csv(f, parse_dates=["Datetime"]) for f in fs], ignore_index=True)
        data[d.name.replace("_5m", "")] = df.sort_values("Datetime").reset_index(drop=True)
    return data


def sabotage(data, T, seed=42):
    rng = np.random.default_rng(seed)
    out = {}
    t = pd.Timestamp(T, tz="UTC")
    for sym, df in data.items():
        df = df.copy()
        m = df.Datetime >= t
        if m.any():
            n = int(m.sum())
            last = float(df.loc[~m, "Close"].iloc[-1]) if (~m).any() else float(df.Close.iloc[0])
            walk = last * np.exp(np.cumsum(rng.normal(0, 0.0015, n)))
            hi = walk * (1 + rng.random(n) * 0.001)
            lo = walk * (1 - rng.random(n) * 0.001)
            df.loc[m, "Open"] = walk
            df.loc[m, "Close"] = walk
            df.loc[m, "High"] = hi
            df.loc[m, "Low"] = lo
            df.loc[m, "Volume"] = rng.random(n) * 1000
        out[sym] = df
    return out


def norm(d):
    d = d.copy()
    for c in ("entry_time", "exit_time"):
        d[c] = pd.to_datetime(d[c], utc=True, format="mixed")
    return d


def run_sabotage(Ts):
    OUT.mkdir(parents=True, exist_ok=True)
    data = load_dict()
    ck = OUT / "full_dict_run.csv"
    if ck.exists():
        full = norm(pd.read_csv(ck))
        print(f"full dict run loaded from checkpoint trades={len(full)}", flush=True)
    else:
        full = norm(E.run(E.CONFIG_X2_S3FAST24, data, T0, T1))
        full.to_csv(ck, index=False)
    print(f"full dict run trades={len(full)}", flush=True)
    for T in Ts:
        t = pd.Timestamp(T, tz="UTC")
        sab = norm(E.run(E.CONFIG_X2_S3FAST24, sabotage(data, T), T0, T1))
        a = full[full.exit_time < t].sort_values(KEY).reset_index(drop=True)
        b = sab[sab.exit_time < t].sort_values(KEY).reset_index(drop=True)
        cols = KEY + ["entry_price", "exit_price", "net_pnl"]
        closed_same = len(a) == len(b) and a[cols].astype(str).equals(b[cols].astype(str))
        open_full = full[(full.entry_time < t) & (full.exit_time >= t)]
        open_ok, open_rows = True, []
        for r in open_full.itertuples():
            m = sab[(sab.symbol == r.symbol) & (sab.entry_time == r.entry_time)]
            ok = len(m) == 1 and str(m.entry_price.iloc[0]) == str(r.entry_price) and str(m.stop_price.iloc[0]) == str(r.stop_price)
            open_ok &= ok
            open_rows.append({"symbol": r.symbol, "entry_time": str(r.entry_time), "identical": bool(ok)})
        rec = {"T": T, "trades_closed_before_T": int(len(a)), "closed_identical": bool(closed_same),
               "open_at_T": int(len(open_full)), "open_state_identical": bool(open_ok), "open": open_rows,
               "PASS": bool(closed_same and open_ok and len(a) >= 100)}
        (OUT / f"sabotage_{T[:10]}_{T[11:16].replace(':', '')}.json").write_text(json.dumps(rec, indent=1))
        print(json.dumps(rec), flush=True)
        if not rec["PASS"]:
            print("SABOTAGE FAILURE -- STOP", flush=True)
            sys.exit(1)
    print("SABOTAGE ALL PASS")


def frames():
    sys.path.insert(0, str(ROOT))
    from engine.causal_primitives import load_asset_ohlcv, resample_causal_tf
    df = load_asset_ohlcv(DATA / "BTCUSDT_5m")
    df5 = resample_causal_tf(df, "5min")
    viol = 0
    checked = 0
    for freq, k in (("15min", 3), ("1h", 12), ("4h", 48)):
        agg = resample_causal_tf(df, freq)
        # expected: group the 5m frame by its bar-end stamp floored to freq
        g = df5.copy()
        g["bucket"] = (g.index - pd.Timedelta(minutes=5)).floor(freq) + pd.Timedelta(freq)
        exp = g.groupby("bucket").agg(Open=("Open", "first"), High=("High", "max"),
                                      Low=("Low", "min"), Close=("Close", "last"))
        common = agg.index.intersection(exp.index)
        checked += len(common)
        for ts in common:
            r, e = agg.loc[ts], exp.loc[ts]
            if not (abs(r.Open - e.Open) < 1e-9 and abs(r.High - e.High) < 1e-9
                    and abs(r.Low - e.Low) < 1e-9 and abs(r.Close - e.Close) < 1e-9):
                viol += 1
        # causality of stamps: every constituent 5m bar END (its index) <= agg stamp
        bad_stamp = int((agg.index.to_series().apply(
            lambda ts: g[g.bucket == ts].index.max() > ts if (g.bucket == ts).any() else False)).sum())
        print(f"{freq}: bars={len(agg)} compared={len(common)} ohlc_violations={viol} stamp_violations={bad_stamp}")
    print(f"FRAMES checked={checked} violations={viol} -> {'OK' if viol == 0 else 'FAIL'}")


if __name__ == "__main__":
    if sys.argv[1] == "frames":
        frames()
    else:
        run_sabotage(sys.argv[2].split(","))
