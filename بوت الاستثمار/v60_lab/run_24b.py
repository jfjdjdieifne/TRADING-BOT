#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Phase 2.4b -- causal full baseline (single seat) on IS, B_open, OOS_C
(+ OOS_A informational). Every run is checkpointed to its own CSV the
moment it finishes; existing checkpoints are never recomputed.
Matrix per owner order: {x2, x2+C1a} x fill{touch, through_1bp,
through_tick} x slippage{0,5} x fee=10, plus fee=7.5 for through_1bp only.
Metrics (closed-trade equity): final_equity = 100 + sum(net_pnl);
maxDD on the exit-ordered closed equity curve; Calmar = return/maxDD.
"""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import engine_v60 as E

OUT = ROOT / "results" / "v60" / "phase24b"
LEGACY = ROOT / "data" / "binance_5m"
PARQUET = ROOT / "data" / "binance_5m_v60"
BASE8 = ["BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT", "ADAUSDT",
         "AVAXUSDT", "LINKUSDT"]
WINDOWS = {"IS": ("2023-01-01", "2024-12-31"),
           "B_open": ("2019-01-01", "2021-12-31"),
           "OOS_C": ("2023-01-01", "2026-11-30"),
           "OOS_A": ("2025-01-01", "2026-11-30")}

_bopen_cache = {}


def bopen_data():
    if "d" not in _bopen_cache:
        d = {}
        for s in BASE8:
            df = pd.read_parquet(PARQUET / f"{s}_5m.parquet")
            df = df.rename(columns={"open": "Open", "high": "High",
                                    "low": "Low", "close": "Close",
                                    "volume": "Volume"})
            df["Datetime"] = pd.to_datetime(df.Datetime).dt.tz_localize(None)
            df = df[(df.Datetime >= "2018-10-01") & (df.Datetime <= "2022-01-15")]
            d[f"{s}_5m"] = df.reset_index(drop=True)
        _bopen_cache["d"] = d
    return _bopen_cache["d"]


def ticks():
    ck = OUT / "ticks_base8.json"
    if ck.exists():
        return json.loads(ck.read_text())
    out = {}
    for s in BASE8:
        df = pd.read_parquet(PARQUET / f"{s}_5m.parquet",
                             columns=["open", "high", "low", "close"])
        vals = np.unique(np.round(df.to_numpy().ravel(), 8))
        diffs = np.diff(vals)
        out[f"{s}_5m"] = float(diffs[diffs > 1e-12].min())
    OUT.mkdir(parents=True, exist_ok=True)
    ck.write_text(json.dumps(out, indent=1))
    return out


def metrics(tr, meta):
    tr = tr.copy()
    if len(tr):
        tr["exit_time"] = pd.to_datetime(tr.exit_time, utc=True, format="mixed")
        eq = 100.0 + tr.sort_values("exit_time").net_pnl.cumsum()
        curve = pd.concat([pd.Series([100.0]), eq.reset_index(drop=True)])
        dd = float(((curve.cummax() - curve) / curve.cummax()).max())
        gp = float(tr.loc[tr.net_pnl > 0, "net_pnl"].sum())
        gl = float(-tr.loc[tr.net_pnl < 0, "net_pnl"].sum())
        final = 100.0 + float(tr.net_pnl.sum())
        m = dict(meta, n=int(len(tr)), final_equity=final,
                 return_pct=final - 100.0, maxDD_pct=dd * 100,
                 Calmar=((final / 100 - 1) / dd if dd > 0 else float("inf")),
                 WR_pct=float((tr.net_pnl > 0).mean() * 100),
                 avg_R=float(tr.R.mean()), sum_R=float(tr.R.sum()),
                 n_Rge5=int((tr.R >= 5).sum()), n_Rge10=int((tr.R >= 10).sum()),
                 PF=(gp / gl if gl > 0 else float("inf")),
                 n_C1A=int((tr.exit_reason == "C1A_FLOOR").sum()))
    else:
        m = dict(meta, n=0, final_equity=100.0, return_pct=0.0, maxDD_pct=0.0,
                 Calmar=0.0, WR_pct=0.0, avg_R=0.0, sum_R=0.0, n_Rge5=0,
                 n_Rge10=0, PF=0.0, n_C1A=0)
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--windows", default="IS,B_open,OOS_C,OOS_A")
    ap.add_argument("--variants", default="x2,x2c1a")
    ap.add_argument("--fills", default="touch,through_1bp,through_tick")
    ap.add_argument("--slips", default="0,5")
    ap.add_argument("--fees", default="10")   # fee=10 matrix; 7.5 added below
    ap.add_argument("--fee75", action="store_true",
                    help="only through_1bp fee=7.5 runs")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    tk = ticks()
    jobs = []
    for w in a.windows.split(","):
        for var in a.variants.split(","):
            if a.fee75:
                combos = [("through_1bp", s, 7.5) for s in (0, 5)]
            else:
                combos = [(f, s, 10.0) for f in a.fills.split(",")
                          for s in [float(x) for x in a.slips.split(",")]]
            for fill, slip, fee in combos:
                jobs.append((w, var, fill, slip, fee))
    rows = []
    for w, var, fill, slip, fee in jobs:
        name = f"{var}__{w}__{fill}__s{int(slip)}__f{fee}"
        ck = OUT / f"{name}.csv"
        meta = dict(run=name, window=w, variant=var, fill_model=fill,
                    slippage_bps=slip, fee_bps=fee)
        if ck.exists():
            tr = pd.read_csv(ck)
            print(f"SKIP checkpoint {name} n={len(tr)}", flush=True)
        else:
            cfg = dict(E.CONFIG_X2_S3FAST24)
            cfg.update(fill_model=fill, slippage_bps=slip, fee_bps=fee)
            if fill == "through_tick":
                cfg["fill_tick"] = tk
            if var == "x2c1a":
                cfg["c1a"] = {"trigger": 3.0, "floor": 0.5}
            t0, t1 = WINDOWS[w]
            data = bopen_data() if w == "B_open" else LEGACY
            print(f"RUN {name} ...", flush=True)
            tr = E.run(cfg, data, t0, t1)
            tr.to_csv(ck, index=False)
            print(f"DONE {name} n={len(tr)} checkpoint saved", flush=True)
        rows.append(metrics(tr, meta))
        pd.DataFrame(rows).to_csv(OUT / f"metrics_partial_{a.windows.replace(',', '_')}_{'f75' if a.fee75 else 'f10'}.csv", index=False)
    print(pd.DataFrame(rows).to_string(index=False), flush=True)


if __name__ == "__main__":
    main()
