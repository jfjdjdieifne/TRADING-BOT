#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Section 3 diagnostics from the RB books (x2 through_1bp slip2 fee10).
No rule is changed. Outputs CSVs + prints tables for FINAL_REPORT."""
from __future__ import annotations
import sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import metrics_v60 as M

OUT = ROOT / "results" / "v60" / "diag"
BOOKS = {w: ROOT / f"results/v60/phase24b/x2__{w}__through_1bp__s2__f10.0.csv"
         for w in ("IS", "OOS_A", "B_open", "OOS_C")}


def load(w):
    tr = pd.read_csv(BOOKS[w])
    tr["entry_time"] = pd.to_datetime(tr.entry_time, utc=True, format="mixed")
    tr["exit_time"] = pd.to_datetime(tr.exit_time, utc=True, format="mixed")
    tr["coin"] = tr.symbol.str.replace("_5m", "", regex=False)
    return tr.sort_values("exit_time").reset_index(drop=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    books = {w: load(w) for w in BOOKS}
    # 3.1 yearly
    rows = []
    for w, tr in books.items():
        eq = 100 + tr.net_pnl.cumsum()
        eq.index = tr.exit_time
        yrs = eq.index.year
        for y, g in tr.groupby(tr.exit_time.dt.year):
            upto = eq[yrs <= y]
            prev = eq[yrs < y]
            start = float(prev.iloc[-1]) if len(prev) else 100.0
            end = float(upto.iloc[-1]) if len(upto) else start
            seg = pd.concat([pd.Series([start]), eq[yrs == y].reset_index(drop=True)])
            dd = float(((seg.cummax() - seg) / seg.cummax()).max() * 100)
            rows.append(dict(window=w, year=int(y), return_pct=(end / start - 1) * 100,
                             maxDD_pct=dd, n_trades=len(g), n_Rge5=int((g.R >= 5).sum()),
                             WR_pct=float((g.net_pnl > 0).mean() * 100)))
    Y = pd.DataFrame(rows); Y.to_csv(OUT / "sec31_yearly.csv", index=False)
    print("== 3.1 yearly ==\n" + Y.to_string(index=False), flush=True)
    # 3.2 best/worst months
    rows = []
    for w, tr in books.items():
        mr = M.monthly_returns(tr, w)
        tr["exit_month"] = tr.exit_time.dt.strftime("%Y-%m")
        for mo in list(mr.nlargest(5).index) + list(mr.nsmallest(5).index):
            g = tr[tr.exit_month == mo]
            big = g.loc[g.R.idxmax()] if len(g) else None
            rows.append(dict(window=w, month=mo, return_pct=float(mr[mo] * 100),
                             n_trades=len(g),
                             biggest=(f"{big.coin} R={big.R:+.1f} stop%={big.risk_pct:.2f} "
                                      f"{big.exit_reason}") if big is not None else "—"))
    BM = pd.DataFrame(rows); BM.to_csv(OUT / "sec32_bestworst_months.csv", index=False)
    print("== 3.2 best/worst months ==\n" + BM.to_string(index=False), flush=True)
    # 3.3 losses anatomy (all windows pooled per window)
    for key, col in (("exit_reason", "exit_reason"), ("coin", "coin")):
        rows = []
        for w, tr in books.items():
            for k, g in tr.groupby(col):
                rows.append(dict(window=w, **{key: k}, n=len(g), sum_R=float(g.R.sum()),
                                 losses_n=int((g.net_pnl < 0).sum()),
                                 losses_R=float(g.loc[g.net_pnl < 0, "R"].sum())))
        D = pd.DataFrame(rows); D.to_csv(OUT / f"sec33_by_{key}.csv", index=False)
        print(f"== 3.3 by {key} ==\n" + D.to_string(index=False), flush=True)
    rows = []
    for w, tr in books.items():
        for y, g in tr.groupby(tr.exit_time.dt.year):
            rows.append(dict(window=w, year=int(y), n=len(g), sum_R=float(g.R.sum()),
                             losses_R=float(g.loc[g.net_pnl < 0, "R"].sum())))
    D = pd.DataFrame(rows); D.to_csv(OUT / "sec33_by_year.csv", index=False)
    print("== 3.3 by year ==\n" + D.to_string(index=False), flush=True)
    # 3.5 drop-top-N
    rows = []
    for w, tr in books.items():
        base = 100 + tr.net_pnl.sum()
        for n in (3, 5, 10):
            t2 = tr.drop(tr.nlargest(n, "net_pnl").index)
            rows.append(dict(window=w, drop_top=n, final_equity=float(100 + t2.net_pnl.sum()),
                             base_final=float(base),
                             pct_of_base=float((100 + t2.net_pnl.sum() - 100) / (base - 100) * 100)))
    DT = pd.DataFrame(rows); DT.to_csv(OUT / "sec35_droptop.csv", index=False)
    print("== 3.5 drop-top ==\n" + DT.to_string(index=False), flush=True)
    print("DIAG DONE", flush=True)


if __name__ == "__main__":
    main()
