#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Section 1 reconciliation: every finished book under the 0.9 metrics,
plus Buy&Hold BTC and the equal-weight monthly-rebalanced basket per
window (from 1h closes; benchmark DD is on monthly closes)."""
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
CACHE = ROOT / "results" / "v60" / "oracle" / "h1_cache"
BASE8 = ["BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT", "ADAUSDT",
         "AVAXUSDT", "LINKUSDT"]


def from_monthly(mr, n_trades=0):
    eq = 100 * (1 + mr).cumprod()
    curve = pd.concat([pd.Series([100.0]), eq.reset_index(drop=True)])
    dd = float(((curve.cummax() - curve) / curve.cummax()).max())
    final = float(eq.iloc[-1]); n = len(mr)
    cagr = (final / 100) ** (12 / n) - 1
    return dict(n_trades=n_trades, final_equity=final, geo_monthly=((final / 100) ** (1 / n) - 1) * 100,
                CAGR=cagr * 100, maxDD_pct=dd * 100, Calmar=(cagr / dd if dd else float("inf")),
                median_monthly=float(mr.median() * 100), p10_monthly=float(mr.quantile(.1) * 100),
                worst_month=float(mr.min() * 100), best_month=float(mr.max() * 100),
                months_ge0=int((mr >= 0).sum()), months_ge10=int((mr >= .1).sum()),
                months_ge20=int((mr >= .2).sum()), months_ge50=int((mr >= .5).sum()),
                n_months=n)


def bench(window):
    src = "parquet" if window == "B_open" else "legacy"
    a, b = M.WINDOWS[window]
    per = {}
    for sym in BASE8:
        d = pd.read_csv(CACHE / f"{sym}_{src}.csv.gz", parse_dates=["ts"])
        if getattr(d.ts.dt, "tz", None) is not None:
            d["ts"] = d.ts.dt.tz_convert("UTC").dt.tz_localize(None)
        d = d[(d.ts >= a) & (d.ts <= pd.Timestamp(b) + pd.Timedelta(days=1))]
        g = d.groupby(d.ts.dt.strftime("%Y-%m")).close
        per[sym] = g.last() / g.first() - 1
    P = pd.DataFrame(per)
    months = [str(m) for m in pd.period_range(a, b, freq="M")]
    btc = P["BTCUSDT"].reindex(months).fillna(0)
    basket = P.mean(axis=1).reindex(months).fillna(0)
    return btc, basket


def main():
    rows = []
    books = {
        ("B_open", "x2", "through_1bp", 2, 10): ROOT / "results/v60/phase24b/x2__B_open__through_1bp__s2__f10.0.csv",
        ("IS", "x2", "through_1bp", 2, 10): ROOT / "results/v60/phase24b/x2__IS__through_1bp__s2__f10.0.csv",
        ("OOS_A", "x2", "through_1bp", 2, 10): ROOT / "results/v60/phase24b/x2__OOS_A__through_1bp__s2__f10.0.csv",
        ("OOS_C", "x2", "through_1bp", 2, 10): ROOT / "results/v60/phase24b/x2__OOS_C__through_1bp__s2__f10.0.csv",
        ("B_open", "x2", "touch", 0, 10): ROOT / "results/v60/phase24b/x2__B_open__touch__s0__f10.0.csv",
    }
    cells = ROOT / "results" / "v60" / "cells"
    if cells.exists():
        for f in sorted(cells.glob("*.csv")):
            if f.name != "metrics_log.csv":
                books[("cells", f.stem, "", "", "")] = f
    for (w, var, fill, slip, fee), p in books.items():
        if not p.exists():
            continue
        tr = pd.read_csv(p)
        window = w if w in M.WINDOWS else None
        if window is None:
            continue
        m = M.book_metrics(tr, window)
        rows.append(dict(window=window, variant=var, fill=fill, slip=slip, fee=fee,
                         **m))
    R = pd.DataFrame(rows)
    R.to_csv(OUT / "sec1_reconciliation.csv", index=False)
    print(R.to_string(index=False), flush=True)
    brows = []
    for w in ("IS", "OOS_A", "B_open", "OOS_C"):
        btc, basket = bench(w)
        brows.append(dict(window=w, benchmark="Buy&Hold BTC", **from_monthly(btc)))
        brows.append(dict(window=w, benchmark="Basket EW monthly-rebal", **from_monthly(basket)))
    B = pd.DataFrame(brows)
    B.to_csv(OUT / "sec1_benchmarks.csv", index=False)
    print(B.to_string(index=False), flush=True)
    print("RECONCILE DONE", flush=True)


if __name__ == "__main__":
    main()
