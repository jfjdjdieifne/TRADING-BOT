#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_v66_vault.py -- Weekly Ratchet Vault & harvest plans on the frozen
champion 43-month book (same trades, same R; sizing/harvest only).
Plans: monthly_salary | monthly_fifty | weekly40 | weekly30_brake
(+ hyper A/A+ leverage variant of the brake plan). Capitals 100/300/500.
Outputs results/v66_vault.json."""
from __future__ import annotations
import json, sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lab_v61_report as R
import lab_v62_analysis as A62

RES = HERE / "results"
FCOST = 0.0004
CAPS = {"C": (1.0, 0.010), "B": (2.2, 0.022), "A": (3.2, 0.028), "A+": (4.0, 0.032)}
CAPS_HYPER = dict(CAPS, A=(3.8, 0.028), **{"A+": (4.5, 0.032)})


def run_plan(book, plan, cap0, hyper=False):
    d = book.sort_values("entry_time").reset_index(drop=True)
    caps = CAPS_HYPER if hyper else CAPS
    cash = cap0; pocket = 0.0; streak = 0; win_streak = 0
    peak = cap0; maxdd = 0.0
    period_key = None; period_start = cap0
    weeks = {}          # iso-week -> dict
    monthly_pocket = {} # ym -> swept
    weekly_pocket = {}  # iso-week -> swept

    def sweep(frac, key, is_week):
        nonlocal cash, pocket, peak, period_start
        if plan == "monthly_salary":
            wd = max(0.0, cash - cap0)          # reference: sweep all above capital
        else:
            wd = frac * max(0.0, cash - period_start)
        if wd > 0:
            pocket += wd; cash -= wd; peak = max(cap0, peak - wd)
            tgt = weekly_pocket if is_week else monthly_pocket
            tgt[key] = tgt.get(key, 0.0) + wd
        period_start = cash

    for tr in d.itertuples():
        wk = tr.exit_time.strftime("%G-W%V"); ym = str(tr.exit_time)[:7]
        key = wk if plan.startswith("weekly") else ym
        if period_key is not None and key != period_key:
            sweep({"monthly_salary": 1.0, "monthly_fifty": 0.5,
                   "weekly40": 0.40, "weekly30_brake": 0.30}[plan],
                  period_key, plan.startswith("weekly"))
        if period_key != key:
            period_key = key
            if plan.startswith("weekly"):
                weeks.setdefault(key, {"start": cash, "pnl": 0.0, "swept": 0.0})
        g, sc = R.grade61(tr, streak)
        lev, cap_pct = caps[g]
        if hyper and win_streak >= 1 and g in ("A", "A+"):
            lev, cap_pct = caps[g]
        if plan == "weekly30_brake":
            dd_now = (peak - cash) / peak if peak > 0 else 0.0
            if dd_now > 0.04:
                lev *= 0.65; cap_pct *= 0.65
        unit = float(tr.net_pnl) / float(tr.notional) if float(tr.notional) > 0 else 0.0
        notional = cash * lev / (1.0 + lev * FCOST)
        maxn = cash * cap_pct / max(float(tr.risk_pct) / 100.0 + 2 * FCOST, 1e-9)
        notional = min(notional, maxn)
        sym, px = A62.real_price(tr)
        if notional < A62.min_notional(sym, px):
            continue
        pnl = notional * unit
        cash += pnl
        if plan.startswith("weekly"):
            weeks[key]["pnl"] += pnl
        peak = max(peak, cash)
        maxdd = max(maxdd, (peak - cash) / peak if peak > 0 else 0.0)
        streak = streak + 1 if float(tr.R) <= -0.50 else 0
        win_streak = win_streak + 1 if pnl > 0 else 0
    if period_key is not None:
        sweep({"monthly_salary": 1.0, "monthly_fifty": 0.5,
               "weekly40": 0.40, "weekly30_brake": 0.30}[plan],
              period_key, plan.startswith("weekly"))
    # weekly pocket series (for vault plans, sweeps are weekly already)
    wk_series = []
    if plan.startswith("weekly"):
        for k in sorted(weeks):
            wk_series.append({"week": k, "start": round(weeks[k]["start"], 2),
                              "pnl": round(weeks[k]["pnl"], 2),
                              "swept": round(weekly_pocket.get(k, 0.0), 2)})
        for r in wk_series:
            r["end"] = round(r["start"] + r["pnl"] - r["swept"], 2)
    def avg_by_year(series: dict, per: str):
        by = {}
        for k, v in series.items():
            y = k[:4]
            by.setdefault(y, []).append(v)
        if per == "week":
            return {y: round(float(np.mean(v)), 2) for y, v in by.items()}
        return {y: round(float(np.sum(v)), 2) for y, v in by.items()}
    # monthly pocket derived from weekly/monthly sweep maps by exit month approx:
    mp = {}
    src = weekly_pocket if plan.startswith("weekly") else monthly_pocket
    if plan.startswith("weekly"):
        # rebuild monthly pocket from weekly series using week->month of its Monday is
        # overkill; report weekly-derived monthly sums via weekly_pocket keys' year only.
        pass
    return {"plan": plan + ("_hyper" if hyper else ""), "cap": cap0,
            "pocket": round(pocket, 2), "final_active": round(cash, 2),
            "wealth": round(pocket + cash, 2), "maxdd_pct": round(maxdd * 100, 1),
            "avg_weekly_pocket_by_year": avg_by_year(weekly_pocket, "week") if plan.startswith("weekly") else {},
            "monthly_pocket_by_year": avg_by_year(monthly_pocket if not plan.startswith("weekly") else {}, "month"),
            "worst_week_pnl": round(min((r["pnl"] for r in wk_series), default=0.0), 2),
            "weeks": wk_series}


def main():
    book = pd.read_csv(RES / "v65_champion43_book.csv")
    for c in ("entry_time", "exit_time"):
        book[c] = pd.to_datetime(book[c], utc=True, format="mixed")
    out = {}
    for plan, hyper in (("monthly_salary", False), ("monthly_fifty", False),
                        ("weekly40", False), ("weekly30_brake", False),
                        ("weekly30_brake", True)):
        name = plan + ("_hyper" if hyper else "")
        out[name] = {}
        for cap in (100.0, 300.0, 500.0):
            r = run_plan(book, plan, cap, hyper)
            out[name][str(int(cap))] = r
            print(name, int(cap), "pocket", r["pocket"], "final", r["final_active"],
                  "wealth", r["wealth"], "dd", r["maxdd_pct"], flush=True)
    (RES / "v66_vault.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print("written v66_vault.json")


if __name__ == "__main__":
    main()
