#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""run_v62.py -- v62-monster runner. Registered in trials.csv BEFORE use.
Usage:
  python3 run_v62.py <window> e1 <k> [fill slip]     control + E1 offset k
  python3 run_v62.py <window> base 0 [fill slip]     control (v61 Phase-3 books)
  python3 run_v62.py <window> delay 0                control, 1-bar delay fill
windows: IS | B_open | OOS_C | B_sealed (B_sealed needs unseal flag in code
path below and is allowed ONCE -- the caller must have registered the look).
Costs default: through_1bp + slip2 + fee10, capital $100.
Calmar = CAGR / maxDD (the registry definition: RB_IS 2.88, RB_Bopen 2.25,
RB_OOSC 2.46). Checkpoints in results/v62/, never recomputed.
"""
from __future__ import annotations
import sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import engine_v60 as E
from run_24b import bopen_data, LEGACY, WINDOWS as W24

OUT = ROOT / "results" / "v62"
WINDOWS = dict(W24)
WINDOWS["B_sealed"] = ("2022-01-01", "2022-12-31")
YEARS = {"IS": 2.0, "B_open": 3.0, "OOS_C": 47 / 12, "OOS_A": 23 / 12,
         "B_sealed": 1.0}
PARQUET = ROOT / "data" / "binance_5m_v60"
BASE8 = ["BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT", "ADAUSDT",
         "AVAXUSDT", "LINKUSDT"]


def sealed_data():
    d = {}
    for s in BASE8:
        df = pd.read_parquet(PARQUET / f"{s}_5m.parquet")
        df = df.rename(columns={"open": "Open", "high": "High", "low": "Low",
                                "close": "Close", "volume": "Volume"})
        df["Datetime"] = pd.to_datetime(df.Datetime).dt.tz_localize(None)
        df = df[(df.Datetime >= "2021-10-01") & (df.Datetime <= "2023-01-15")]
        d[f"{s}_5m"] = df.reset_index(drop=True)
    return d


def metrics(tr, window):
    if not len(tr):
        return dict(n=0, final=100.0, Calmar=0.0, maxDD_pct=0.0, WR_pct=0.0,
                    n_Rge5=0, n_Rge10=0, med_month=0.0, p10_month=0.0,
                    signals_per_week=0.0)
    tr = tr.copy()
    tr["exit_time"] = pd.to_datetime(tr.exit_time, utc=True, format="mixed")
    eq = 100.0 + tr.sort_values("exit_time").net_pnl.cumsum()
    curve = pd.concat([pd.Series([100.0]), eq.reset_index(drop=True)])
    dd = float(((curve.cummax() - curve) / curve.cummax()).max())
    final = 100.0 + float(tr.net_pnl.sum())
    yrs = YEARS[window]
    cagr = (final / 100.0) ** (1 / yrs) - 1
    monthly = tr.set_index("exit_time").net_pnl.resample("ME").sum()
    et = pd.to_datetime(tr.entry_time, utc=True, format="mixed")
    weeks = max((et.max() - et.min()).days / 7.0, 1.0)
    return dict(n=int(len(tr)), final=round(final, 2),
                Calmar=round(cagr / dd, 2) if dd > 0 else float("inf"),
                maxDD_pct=round(dd * 100, 2),
                WR_pct=round(float((tr.net_pnl > 0).mean() * 100), 1),
                n_Rge5=int((tr.R >= 5).sum()), n_Rge10=int((tr.R >= 10).sum()),
                med_month=round(float(monthly.median()), 2),
                p10_month=round(float(monthly.quantile(0.10)), 2),
                signals_per_week=round(len(tr) / weeks, 2),
                confirm_ge0_share=round(float((tr.confirm_idx >= 0).mean()), 3))


def main():
    window, kind = sys.argv[1], sys.argv[2]
    kval = float(sys.argv[3])
    fill = sys.argv[4] if len(sys.argv) > 4 else "through_1bp"
    slip = float(sys.argv[5]) if len(sys.argv) > 5 else 2
    OUT.mkdir(parents=True, exist_ok=True)
    tag = (f"e1_k{kval:.2f}" if kind == "e1" else kind)
    ck = OUT / f"{tag}__{window}__{fill}__s{int(slip)}.csv"
    if ck.exists():
        tr = pd.read_csv(ck)
        print(f"SKIP checkpoint {ck.name} n={len(tr)}", flush=True)
    else:
        cfg = dict(E.CONFIG_X2_S3FAST24)
        cfg.update(fill_model=fill, slippage_bps=slip, fee_bps=10)
        if kind == "e1":
            cfg["e1_k"] = kval
        elif kind == "delay":
            cfg["fill_model"] = "next_bar"
        if window == "B_sealed":
            cfg["unseal_B"] = True     # Phase 4 only; look pre-registered
        t0, t1 = WINDOWS[window]
        if window == "B_open":
            data = bopen_data()
        elif window == "B_sealed":
            data = sealed_data()
        else:
            data = LEGACY
        print(f"RUN {ck.name} ...", flush=True)
        tr = E.run(cfg, data, t0, t1)
        tr.to_csv(ck, index=False)
        print(f"DONE {ck.name} n={len(tr)}", flush=True)
    print({"run": ck.name, **metrics(tr, window)}, flush=True)


if __name__ == "__main__":
    main()
