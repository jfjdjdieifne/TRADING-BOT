#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""run_v61.py -- v61 Phase 4 arms, registered in trials.csv BEFORE running.
Usage: python3 run_v61.py <window> <arm>
windows: IS | B_open | OOS_C ; arms: control | truesweep | fidelity_true
Costs frozen by mission: through_1bp + slip2 + fee10, capital $100.
Checkpoint per arm/window in results/v61/; existing checkpoints never
recomputed. Metrics mirror run_24b.metrics (closed-trade equity curve).
"""
from __future__ import annotations
import sys
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import engine_v60 as E
from run_24b import metrics, bopen_data, LEGACY, WINDOWS

OUT = ROOT / "results" / "v61"


def main():
    window, arm = sys.argv[1], sys.argv[2]
    OUT.mkdir(parents=True, exist_ok=True)
    ck = OUT / f"{arm}__{window}.csv"
    if ck.exists():
        tr = pd.read_csv(ck)
        print(f"SKIP checkpoint {ck.name} n={len(tr)}", flush=True)
    else:
        cfg = dict(E.CONFIG_X2_S3FAST24)
        cfg.update(fill_model="through_1bp", slippage_bps=2, fee_bps=10,
                   arm=arm)
        if arm == "fidelity_true":
            g = dict(cfg["engine_globals"])
            g["ENTRY_BRAIN"] = "dual"   # CISD entry, next-bar fill path
            cfg["engine_globals"] = g
        t0, t1 = WINDOWS[window]
        data = bopen_data() if window == "B_open" else LEGACY
        print(f"RUN {arm} {window} ...", flush=True)
        tr = E.run(cfg, data, t0, t1)
        tr.to_csv(ck, index=False)
        print(f"DONE {arm} {window} n={len(tr)}", flush=True)
    m = metrics(tr, dict(run=f"{arm}__{window}"))
    if len(tr):
        et = pd.to_datetime(tr.entry_time, utc=True, format="mixed")
        weeks = max((et.max() - et.min()).days / 7.0, 1.0)
        spw = len(tr) / weeks
        cshare = float((tr.confirm_idx >= 0).mean())
    else:
        spw, cshare = 0.0, 0.0
    print({"arm": f"{arm}__{window}", "n": m["n"], "final": round(m["final_equity"], 2),
           "net": round(m["final_equity"] - 100, 2), "Calmar": round(m["Calmar"], 2),
           "maxDD_pct": round(m["maxDD_pct"], 2), "WR_pct": round(m["WR_pct"], 1),
           "n_Rge5": m["n_Rge5"], "n_Rge10": m["n_Rge10"],
           "signals_per_week": round(spw, 2), "confirm_ge0_share": round(cshare, 3)},
          flush=True)


if __name__ == "__main__":
    main()
