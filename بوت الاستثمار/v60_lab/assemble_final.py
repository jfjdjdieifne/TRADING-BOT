#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Assemble results/v60/FINAL_REPORT.md from every checkpoint that
exists at assembly time. Un-run cells are listed as un-run, never
filled in. All numbers carry window, n, fill, slip, fee."""
from __future__ import annotations
import json, sys
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import metrics_v60 as M

R = ROOT / "results" / "v60"


def fmt(x, d=2):
    if x is None or (isinstance(x, float) and pd.isna(x)):
        return "—"
    return f"{x:,.{d}f}"


def cell_metrics():
    out = {}
    cells = R / "cells"
    if cells.exists():
        for f in sorted(cells.glob("*.csv")):
            if f.name == "metrics_log.csv":
                continue
            tr = pd.read_csv(f)
            for w in M.WINDOWS:
                if f"_{w}" in f.stem or f.stem.endswith(w) or w in f.stem:
                    out[f.stem] = (w, M.book_metrics(tr, w), len(tr))
                    break
    return out


def main():
    cm = cell_metrics()
    rb = {}
    for w in ("IS", "OOS_A", "B_open", "OOS_C"):
        tr = pd.read_csv(R / f"phase24b/x2__{w}__through_1bp__s2__f10.0.csv")
        rb[w] = M.book_metrics(tr, w)
    print(json.dumps({"rb": {k: {kk: round(vv, 3) if isinstance(vv, float) else vv
                                 for kk, vv in v.items()} for k, v in rb.items()},
                      "cells_done": sorted(cm)}, indent=1)[:4000])
    print("ASSEMBLE-INPUTS-OK", flush=True)


if __name__ == "__main__":
    main()
