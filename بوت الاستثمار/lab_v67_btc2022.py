#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_v67_btc2022.py -- TRUE unseen holdout: champion k1 + v61_turbo on
BTC-only 2022-04..2022-08 (LUNA crash + June capitulation). Data read
from halal_spot BTCUSD_5m (2019-2026 series) into temp dirs data_2022/
+ data_2022_inv/ (frozen dirs untouched). Single-symbol caveat applies:
this tests the strategy brain on an unseen bear regime, not the
8-symbol portfolio diversification."""
from __future__ import annotations
import json, sys
from pathlib import Path
import pandas as pd
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lab_v65_dol_lab as LAB
import lab_v62_analysis as A62

LAB.WINS65["BTC22"] = ("2022-04-01", "2022-08-31")
LAB.DATA = HERE / "data_2022"
LAB.INV = HERE / "data_2022_inv"
s = LAB.build("base", ["BTC22"], 0)
book = pd.read_csv(LAB.OUT / "base__b0__BOOK.csv")
book = book[book.win == "BTC22"].copy()
for c in ("entry_time", "exit_time"):
    book[c] = pd.to_datetime(book[c], utc=True, format="mixed")
out = {"engine_1x_rescale": s, "n_long": int((book.side == "LONG").sum()),
       "n_short": int((book.side == "SHORT").sum())}
for system in ("base1x", "cogturbo"):
    f, m = A62.simulate62(book.copy(), system, cap0=100.0, plan="salary", enforce_min=True)
    mon = f.groupby(f.exit_time.dt.strftime("%Y-%m")).pnl.sum().round(2).to_dict() if len(f) else {}
    out[system] = {"monthly": mon, "total": round(sum(mon.values()), 2),
                   "maxdd_pct": m["maxdd_pct"], "rejected": m["rejected"]}
book = book.sort_values("exit_time").reset_index(drop=True)
los = book.net_pnl <= 0
out["worst_streak"] = int(los.groupby((~los).cumsum()).sum().max()) if len(book) else 0
book["ym"] = book.exit_time.dt.strftime("%Y-%m")
out["monthly_engine"] = book.groupby("ym").apply(
    lambda g: {"n": int(len(g)), "net": round(float(g.net_pnl.sum()), 2),
               "R": round(float(g.R.sum()), 1)}, include_groups=False).to_dict()
(Path(LAB.OUT) / "v67_btc2022_summary.json").write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str))
print(json.dumps(out, ensure_ascii=False, indent=1, default=str))
