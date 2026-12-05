#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_v66_last5_check.py -- champion k1 + v61_turbo on 2026-06..2026-10.
NOTE: these months sit inside MOD_Y2 (in-sample consistency check, NOT
a fresh holdout -- no untouched months remain in local data)."""
from __future__ import annotations
import json, sys
from pathlib import Path
import pandas as pd
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lab_v65_dol_lab as LAB
import lab_v62_analysis as A62

LAB.WINS65["LAST5"] = ("2026-06-01", "2026-10-31")
s = LAB.build("base", ["LAST5"], 0)
book = pd.read_csv(LAB.OUT / "base__b0__BOOK.csv")
book = book[book.win == "LAST5"].copy()
for c in ("entry_time", "exit_time"):
    book[c] = pd.to_datetime(book[c], utc=True, format="mixed")
out = {"engine_1x_rescale": s}
for system in ("base1x", "cogturbo"):
    f, m = A62.simulate62(book.copy(), system, cap0=100.0, plan="salary", enforce_min=True)
    mon = f.groupby(f.exit_time.dt.strftime("%Y-%m")).pnl.sum().round(2).to_dict() if len(f) else {}
    out[system] = {"monthly": mon, "total": round(sum(mon.values()), 2),
                   "maxdd_pct": m["maxdd_pct"], "rejected": m["rejected"]}
book["ym"] = book.exit_time.dt.strftime("%Y-%m")
out["monthly_engine_R"] = book.groupby("ym").R.sum().round(2).to_dict()
out["worst_streak"] = int((book.sort_values("exit_time").net_pnl <= -0.0).groupby(
    (book.sort_values("exit_time").net_pnl > 0).cumsum()).cumcount().max()) if len(book) else 0
(Path(LAB.OUT) / "v66_last5_summary.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
print(json.dumps(out, ensure_ascii=False, indent=1))
