#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Section 0.9 fixed metrics for any v60 trade book. No other definition
of Calmar/CAGR is used anywhere in the final program."""
from __future__ import annotations
import numpy as np
import pandas as pd

WINDOWS = {"IS": ("2023-01-01", "2024-12-31"),
           "OOS_A": ("2025-01-01", "2026-11-30"),
           "B_open": ("2019-01-01", "2021-12-31"),
           "OOS_C": ("2023-01-01", "2026-11-30"),
           "B_sealed": ("2022-01-01", "2022-12-31")}


def monthly_returns(tr, window):
    a, b = WINDOWS[window]
    months = pd.period_range(a, b, freq="M")
    if len(tr) == 0:
        return pd.Series(0.0, index=[str(m) for m in months])
    tr = tr.copy()
    tr["exit_time"] = pd.to_datetime(tr.exit_time, utc=True, format="mixed")
    tr = tr.sort_values("exit_time")
    eqs = pd.Series((100 + tr.net_pnl.cumsum()).values, index=tr.exit_time)
    vals, prev = {}, 100.0
    for mo in months:
        end = (mo + 1).start_time.tz_localize("UTC")
        upto = eqs[eqs.index < end]
        cur = float(upto.iloc[-1]) if len(upto) else prev
        vals[str(mo)] = cur / prev - 1
        prev = cur
    return pd.Series(vals)


def book_metrics(tr, window):
    a, b = WINDOWS[window]
    n_months = len(pd.period_range(a, b, freq="M"))
    if len(tr) == 0:
        return dict(n_trades=0, final_equity=100.0, CAGR=0.0, geo_monthly=0.0,
                    maxDD_pct=0.0, Calmar=0.0, median_monthly=0.0,
                    p10_monthly=0.0, worst_month=0.0, best_month=0.0,
                    months_ge0=0, months_ge5=0, months_ge10=0, months_ge20=0,
                    months_ge50=0, WR_pct=0.0, n_Rge5=0, n_Rge10=0,
                    seat_occupancy_pct=0.0, n_months=n_months)
    tr = tr.copy()
    tr["entry_time"] = pd.to_datetime(tr.entry_time, utc=True, format="mixed")
    tr["exit_time"] = pd.to_datetime(tr.exit_time, utc=True, format="mixed")
    final = 100.0 + float(tr.net_pnl.sum())
    eq = pd.concat([pd.Series([100.0]),
                    (100 + tr.sort_values("exit_time").net_pnl.cumsum())
                    .reset_index(drop=True)])
    dd = float(((eq.cummax() - eq) / eq.cummax()).max())
    cagr = (final / 100.0) ** (12 / n_months) - 1
    mr = monthly_returns(tr, window)
    occ = float((tr.exit_time - tr.entry_time).dt.total_seconds().sum()
                / (pd.Timestamp(b) - pd.Timestamp(a)).total_seconds() * 100)
    return dict(n_trades=int(len(tr)), final_equity=final,
                CAGR=cagr * 100, geo_monthly=((final / 100.0) ** (1 / n_months) - 1) * 100,
                maxDD_pct=dd * 100, Calmar=(cagr / dd if dd > 0 else float("inf")),
                median_monthly=float(mr.median() * 100),
                p10_monthly=float(mr.quantile(0.10) * 100),
                worst_month=float(mr.min() * 100), best_month=float(mr.max() * 100),
                months_ge0=int((mr >= 0).sum()), months_ge5=int((mr >= 0.05).sum()),
                months_ge10=int((mr >= 0.10).sum()), months_ge20=int((mr >= 0.20).sum()),
                months_ge50=int((mr >= 0.50).sum()),
                WR_pct=float((tr.net_pnl > 0).mean() * 100),
                n_Rge5=int((tr.R >= 5).sum()), n_Rge10=int((tr.R >= 10).sum()),
                seat_occupancy_pct=occ, n_months=n_months)
