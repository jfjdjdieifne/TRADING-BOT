#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_v62_analysis.py -- Phase 1: v62 Cognitive Pro vs prior systems on
the frozen k1_bi_anchored_1x 43-month book + Binance MIN_NOTIONAL /
LOT_SIZE realism for capitals $10-$500. Sizing only (Zero Butterfly):
entries/exits/R identical, leverage changes notional only.
Writes results/v62_analysis.json consumed by the report renderer."""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import pandas as pd
import lab_v61_report as R

HERE = Path(__file__).resolve().parent
RES = HERE / "results"
FCOST = 0.0004
MIN_QTY = {"BTCUSDT": 0.001, "ETHUSDT": 0.01}
ALT_MIN_NOTIONAL = 5.0


def grade_pro(tr, streak):
    """v62 Cognitive Pro (owner spec):
    C_DEFENSE 1.0x/1.0% only if streak>=1 OR risk_pct<0.30;
    B_BASE 2.0x/2.2% if streak==0 & risk>=0.30 & score<=2;
    A_STRONG 3.0x/2.8% score==3; A_PLUS 3.5x/3.2% score>=4."""
    if streak >= 1 or float(tr.risk_pct) < 0.30:
        return "C_DEFENSE", -1
    sc = R.score5(tr)
    if sc >= 4:
        return "A_PLUS", sc
    if sc == 3:
        return "A_STRONG", sc
    return "B_BASE", sc


PRO_CAPS = {"C_DEFENSE": (1.0, 0.010), "B_BASE": (2.0, 0.022),
            "A_STRONG": (3.0, 0.028), "A_PLUS": (3.5, 0.032)}


def real_price(tr):
    sym = str(tr.symbol).replace("_5m", "")
    px = float(tr.entry_price)
    if getattr(tr, "side", "LONG") == "SHORT":
        px = 1.0 / px
    return sym, px


def min_notional(sym, px):
    return MIN_QTY[sym] * px if sym in MIN_QTY else ALT_MIN_NOTIONAL


def simulate62(d, system, cap0=100.0, plan="compound", enforce_min=False):
    """Unified path: sizing + month-end withdrawals on ONE path.
    system in R.SYSTEMS keys or 'v62pro'. If enforce_min, a trade whose
    sized notional < Binance MIN_NOTIONAL is legally rejected (skipped,
    streak untouched)."""
    d = d.sort_values("entry_time").reset_index(drop=True)
    cash = cap0; streak = 0; rows = []
    peak = cap0; maxdd = 0.0; maxdd_usd = 0.0
    pocket = 0.0; monthly = {}; yearly_wd = {}
    cur_month = None; month_start_bal = cap0
    rejected = 0

    def apply_withdrawal(ym):
        nonlocal cash, peak, pocket, month_start_bal
        if plan == "salary" and cash > cap0:
            wd = cash - cap0; pocket += wd; cash = cap0
            yearly_wd.setdefault(ym[:4], []).append(wd)
        elif plan == "fifty" and cash > month_start_bal:
            wd = 0.5 * (cash - month_start_bal); pocket += wd; cash -= wd
            yearly_wd.setdefault(ym[:4], []).append(wd)
        peak = cash; month_start_bal = cash

    for tr in d.itertuples():
        ym = str(tr.exit_time)[:7]
        if cur_month is not None and ym != cur_month:
            apply_withdrawal(cur_month)
        if cur_month != ym:
            cur_month = ym; month_start_bal = cash
        if system == "v62pro":
            g, sc = grade_pro(tr, streak); lev, cap_pct = PRO_CAPS[g]
        else:
            label, caps = R.SYSTEMS[system]
            grader = R.grade60 if system == "v60tier" else R.grade61
            g, sc = grader(tr, streak)
            if system == "base1x":
                lev, cap_pct = 1.0, 1.0
            elif "*" in caps:
                lev, cap_pct = caps["*"]
            else:
                lev, cap_pct = caps[g]
        unit = float(tr.net_pnl) / float(tr.notional) if float(tr.notional) > 0 else 0.0
        notional = cash * lev / (1.0 + lev * FCOST)
        maxn = cash * cap_pct / max(float(tr.risk_pct) / 100.0 + 2 * FCOST, 1e-9)
        notional = min(notional, maxn)
        if enforce_min:
            sym, px = real_price(tr)
            if notional < min_notional(sym, px):
                rejected += 1
                rows.append({"entry_time": tr.entry_time, "exit_time": tr.exit_time,
                             "side": tr.side, "symbol": tr.symbol, "grade": g,
                             "score": sc, "lev": lev, "pnl": 0.0, "bal_before": cash,
                             "risk_pct": tr.risk_pct, "R": float(tr.R),
                             "mfe_R": float(tr.mfe_R), "rejected": True})
                continue
        pnl = notional * unit
        rows.append({"entry_time": tr.entry_time, "exit_time": tr.exit_time,
                     "side": tr.side, "symbol": tr.symbol, "grade": g, "score": sc,
                     "lev": lev, "pnl": pnl, "bal_before": cash,
                     "risk_pct": tr.risk_pct, "R": float(tr.R),
                     "mfe_R": float(tr.mfe_R), "rejected": False})
        cash += pnl; monthly[ym] = monthly.get(ym, 0.0) + pnl
        peak = max(peak, cash)
        maxdd = max(maxdd, (peak - cash) / peak if peak > 0 else 0.0)
        maxdd_usd = max(maxdd_usd, peak - cash)
        streak = streak + 1 if float(tr.R) <= -0.50 else 0
    if cur_month is not None:
        apply_withdrawal(cur_month)
    f = pd.DataFrame(rows)
    mv = np.array(list(monthly.values())) if monthly else np.array([0.0])
    wk = f.assign(wk=f.exit_time.dt.strftime("%G-W%V")).groupby("wk").pnl.sum() if len(f) else pd.Series([0.0])
    worst, worst_pct = 0.0, 0.0
    if len(f):
        v = f.pnl.values; bb = f.bal_before.values
        for i in range(len(v) - 3):
            ssum = sum(v[i:i + 4])
            if ssum < worst:
                worst = ssum; worst_pct = ssum / bb[i] * 100 if bb[i] > 0 else 0.0
    m = {"final": round(float(cash), 2), "pocket": round(float(pocket), 2),
         "maxdd_pct": round(float(maxdd * 100), 1), "maxdd_usd": round(float(maxdd_usd), 2),
         "avg_month": round(float(mv.mean()), 2), "avg_week": round(float(wk.mean()), 2),
         "worst4": round(float(worst), 2), "worst4_pct": round(float(worst_pct), 1),
         "rejected": int(rejected), "accepted": int(len(f) - rejected),
         "year_avg": {y: round(float(np.mean(v)), 2) for y, v in sorted(yearly_wd.items())}}
    return f, m


SYSTEMS62 = list(R.SYSTEMS.keys()) + ["v62pro"]
LABELS = {**{k: v[0] for k, v in R.SYSTEMS.items()},
          "v62pro": "v62 Cognitive Pro (1x/2x/3x/3.5x)"}


def main():
    d = pd.concat([R.book("k1_bi_anchored_1x", w) for w in R.WINS],
                  ignore_index=True).sort_values("entry_time")
    out = {"book_n": int(len(d)), "systems": {}, "mincap": {}, "grades": {}}
    for sysname in SYSTEMS62:
        out["systems"][sysname] = {"label": LABELS[sysname]}
        for plan in ("compound", "salary", "fifty"):
            _f, m = simulate62(d, sysname, 100.0, plan)
            out["systems"][sysname][plan] = m
        for cap0 in (100.0, 200.0, 300.0, 500.0):
            _f, m = simulate62(d, sysname, cap0, "salary")
            out["systems"][sysname][f"salary_{int(cap0)}"] = m
            _f, m = simulate62(d, sysname, cap0, "fifty")
            out["systems"][sysname][f"fifty_{int(cap0)}"] = m
    # grade anatomy under v62pro compound path
    f, _m = simulate62(d, "v62pro", 100.0, "compound")
    for gname in ("A_PLUS", "A_STRONG", "B_BASE", "C_DEFENSE"):
        s = f[f.grade == gname]
        if len(s):
            w_, l_ = s[s.pnl > 0], s[s.pnl < 0]
            pf = w_.pnl.sum() / -l_.pnl.sum() if len(l_) and l_.pnl.sum() < 0 else 0.0
            out["grades"][gname] = {"n": int(len(s)), "pct": round(len(s) / len(f) * 100, 1),
                                    "wr": round(float((s.pnl > 0).mean() * 100), 1),
                                    "pf": round(float(pf), 3),
                                    "net_compound_path": round(float(s.pnl.sum()), 2)}
    # minimum-capital realism (compound, MIN_NOTIONAL enforced)
    for cap0 in (10.0, 20.0, 30.0, 50.0, 100.0, 300.0, 500.0):
        f, m = simulate62(d, "v62pro", cap0, "compound", enforce_min=True)
        acc = f[~f.rejected]
        mo = acc.assign(ym=acc.entry_time.dt.strftime("%Y-%m")).groupby("ym").pnl.sum() if len(acc) else pd.Series(dtype=float)
        wk = acc.assign(wk=acc.entry_time.dt.strftime("%G-W%V")).groupby("wk").pnl.sum() if len(acc) else pd.Series(dtype=float)
        # months present in the 43m book
        out["mincap"][str(int(cap0))] = {
            "accepted": m["accepted"], "rejected": m["rejected"],
            "final": m["final"], "net": round(m["final"] - cap0, 2),
            "avg_month": round(float(mo.mean()), 2) if len(mo) else 0.0,
            "avg_week": round(float(wk.mean()), 2) if len(wk) else 0.0,
            "maxdd_pct": m["maxdd_pct"]}
    (RES / "v62_analysis.json").write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(out["systems"]["v62pro"], indent=1, default=str))
    print("MINCAP:", json.dumps(out["mincap"], default=str))
    print("GRADES:", json.dumps(out["grades"], default=str))


if __name__ == "__main__":
    main()
