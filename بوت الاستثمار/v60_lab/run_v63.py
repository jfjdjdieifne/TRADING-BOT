#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""run_v63.py -- v63 dollar-truth arms, registered in trials.csv BEFORE use.
Usage: python3 run_v63.py <window> <kind>
kinds: usd1 (control + flat $1 risk) | usd1floor (usd1 + arm +3R -> floor +1R)
Costs: through_1bp + slip2 + fee10, capital $100. Calmar = CAGR/maxDD.
Checkpoints in results/v63/, never recomputed.
"""
from __future__ import annotations
import sys
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import engine_v60 as E
from run_24b import bopen_data, LEGACY, WINDOWS
from run_v62 import metrics

OUT = ROOT / "results" / "v63"


def main():
    window, kind = sys.argv[1], sys.argv[2]
    OUT.mkdir(parents=True, exist_ok=True)
    ck = OUT / f"{kind}__{window}.csv"
    if ck.exists():
        tr = pd.read_csv(ck)
        print(f"SKIP checkpoint {ck.name} n={len(tr)}", flush=True)
    else:
        cfg = dict(E.CONFIG_X2_S3FAST24)
        cfg.update(fill_model="through_1bp", slippage_bps=2, fee_bps=10)
        g = dict(cfg["engine_globals"])
        if kind in ("usd1", "usd1floor"):
            cfg["arm"] = "usd1"
            g["SIZING"] = "dollarR"
            g["FULL_100_DEPLOY"] = False
            cfg["engine_globals"] = g
        if kind == "usd1floor":
            cfg["c1a"] = {"trigger": 3.0, "floor": 1.0}
        if kind == "knifeoff":
            g["V50_KNIFE_X"] = -99.0
            cfg["engine_globals"] = g
        if kind == "floor":
            cfg["c1a"] = {"trigger": 3.0, "floor": 1.0}
        t0, t1 = WINDOWS[window]
        data = bopen_data() if window == "B_open" else LEGACY
        print(f"RUN {ck.name} ...", flush=True)
        tr = E.run(cfg, data, t0, t1)
        tr.to_csv(ck, index=False)
        print(f"DONE {ck.name} n={len(tr)}", flush=True)
    m = metrics(tr, window)
    if len(tr):
        m["sumR"] = round(float(tr.R.sum()), 1)
        m["risk_usd_med"] = round(float(((tr.entry_price - tr.stop_price).abs() * tr.qty0).median()), 3)
    print({"run": ck.name, **m}, flush=True)


if __name__ == "__main__":
    main()
