#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_v68_sniper.py -- Structural Sniper sizing (Zero Butterfly).
NOISE (score==0 OR risk_pct<0.30, any streak) stays 1.0x; wide
(risk>=0.30) score1-2 = B, score3 = A, score>=4 = A+ -- regardless of
streak (Second-Mouse Institutional Entry: post-stop elite unlocked).
Crosstab-decided rule (pre-registered in the v68 mission): sniper's B
drops to 1.5x for score==2 & streak>=1 because the wide/score2 cells
printed PF 1.74 (streak1) and 0.37 (streak>=2), both < 2.4.
Outputs results/v68_sniper.json (43m matrix for the 3 v68 brains +
segments for all 8 systems; v67/turbo/fixed 43m refs imported from
v67_shredder.json)."""
from __future__ import annotations
import json, sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lab_v61_report as R
import lab_v62_analysis as A62
import lab_v67_shredder as L67

RES = HERE / "results"
FCOST = 0.0004
CAPS68 = {
    "v68_sniper": {"NOISE": (1.0, 0.010), "B": (2.5, 0.024), "B15": (1.5, 0.018),
                   "A": (4.0, 0.032), "A+": (4.5, 0.035)},
    "v68_sniper_turbo": {"NOISE": (1.0, 0.010), "B": (2.8, 0.026),
                         "A": (4.5, 0.034), "A+": (5.0, 0.035)},
    "v68_sniper_shielded": {"NOISE": (1.0, 0.010), "B": (2.8, 0.026),
                            "A": (4.5, 0.034), "A+": (5.0, 0.035)},
}
PLANS = ("salary", "weekly40", "weekly25", "ramp")


def grade68(tr, streak, system):
    sc = R.score5(tr)
    if system not in CAPS68:
        return L67.grade67(tr, streak, system)
    if sc == 0 or float(tr.risk_pct) < 0.30:
        return "NOISE", sc
    if sc in (1, 2):
        if system == "v68_sniper" and sc == 2 and streak >= 1:
            return "B15", sc
        return "B", sc
    if sc == 3:
        return "A", sc
    return "A+", sc


def crosstab(book):
    b = book.copy()
    b["wide"] = b.risk_pct >= 0.30
    b["sb"] = b.streak_at_entry.clip(upper=2); b["sc4"] = b.score.clip(upper=4)
    out = {}
    for wide in (True, False):
        for sc in range(5):
            for st in range(3):
                s = b[(b.wide == wide) & (b.sc4 == sc) & (b.sb == st)]
                key = f"{'wide' if wide else 'narrow'}|score{sc if sc < 4 else '>=4'}|streak{st if st < 2 else '>=2'}"
                out[key] = L67.seg_stats(s)
    return out


def simulate(d, system, cap0=100.0, plan="salary", enforce_min=True):
    d = d.sort_values("entry_time").reset_index(drop=True)
    caps = CAPS68.get(system) or L67.BRAINS67[system]
    shielded = system in ("v68_sniper_shielded", "v67_beast_shielded")
    cash = cap0; pocket = 0.0; streak = 0; peak = cap0; maxdd = 0.0
    period_key = None; period_start = cap0; weeks = {}; monthly_pnl = {}; rows = []

    def sweep(key):
        nonlocal cash, pocket, peak, period_start
        if plan == "salary":
            wd = max(0.0, cash - cap0)
        else:
            f = {"weekly40": 0.40, "weekly25": 0.25}.get(plan)
            if plan == "ramp":
                f = 0.15 if cash < 3.0 * cap0 else 0.50
            wd = f * max(0.0, cash - period_start)
        if wd > 0:
            pocket += wd; cash -= wd; peak = max(cap0, peak - wd)
            if key in weeks:
                weeks[key]["swept"] += wd
        period_start = cash

    for tr in d.itertuples():
        wk = tr.exit_time.strftime("%G-W%V"); ym = str(tr.exit_time)[:7]
        key = ym if plan == "salary" else wk
        if period_key is not None and key != period_key:
            sweep(period_key)
        if period_key != key:
            period_key = key
            if plan != "salary":
                weeks.setdefault(key, {"start": cash, "pnl": 0.0, "swept": 0.0})
        g, sc = grade68(tr, streak, system)
        lev, cap_pct = caps["*"] if "*" in caps else caps[g]
        if shielded and (peak - cash) / peak > 0.05 if peak > 0 else False:
            lev *= 0.65; cap_pct *= 0.65
        unit = float(tr.net_pnl) / float(tr.notional) if float(tr.notional) > 0 else 0.0
        notional = min(cash * lev / (1.0 + lev * FCOST),
                       cash * cap_pct / max(float(tr.risk_pct) / 100.0 + 2 * FCOST, 1e-9))
        if enforce_min:
            sym, px = A62.real_price(tr)
            if notional < A62.min_notional(sym, px):
                rows.append({"exit_time": tr.exit_time, "pnl": 0.0, "bal_before": cash, "rejected": True})
                continue
        pnl = notional * unit
        rows.append({"exit_time": tr.exit_time, "pnl": pnl, "bal_before": cash, "rejected": False})
        cash += pnl; monthly_pnl[ym] = monthly_pnl.get(ym, 0.0) + pnl
        if plan != "salary" and key in weeks:
            weeks[key]["pnl"] += pnl
        peak = max(peak, cash); maxdd = max(maxdd, (peak - cash) / peak if peak > 0 else 0.0)
        streak = streak + 1 if float(tr.R) <= -0.50 else 0
    if period_key is not None:
        sweep(period_key)
    f = pd.DataFrame(rows)
    wk_series = [{"week": k, "start": round(weeks[k]["start"], 2), "pnl": round(weeks[k]["pnl"], 2),
                  "swept": round(weeks[k]["swept"], 2),
                  "end": round(weeks[k]["start"] + weeks[k]["pnl"] - weeks[k]["swept"], 2)}
                 for k in sorted(weeks)]
    wk_pnl = f.assign(wk=f.exit_time.dt.strftime("%G-W%V")).groupby("wk").pnl.sum() if len(f) else pd.Series(dtype=float)
    worst, worst_pct = 0.0, 0.0
    if len(f):
        v = f.pnl.values; bb = f.bal_before.values
        for i in range(len(v) - 3):
            s4 = float(np.sum(v[i:i + 4]))
            if s4 < worst:
                worst, worst_pct = s4, (s4 / bb[i] * 100 if bb[i] > 0 else 0.0)
    tmp = {}
    for r in wk_series:
        tmp.setdefault(r["week"][:4], []).append(r["swept"])
    return {"system": system, "plan": plan, "cap": cap0, "pocket": round(pocket, 2),
            "final_active": round(cash, 2), "wealth": round(pocket + cash, 2),
            "maxdd_pct": round(maxdd * 100, 1),
            "avg_month_pnl": round(float(np.mean(list(monthly_pnl.values()))), 2) if monthly_pnl else 0.0,
            "avg_week_pnl": round(float(wk_pnl.mean()), 2) if len(wk_pnl) else 0.0,
            "worst4": round(float(worst), 2), "worst4_pct": round(float(worst_pct), 1),
            "rejected": int(f.rejected.sum()) if len(f) else 0,
            "monthly_pnl": {k: round(v, 2) for k, v in sorted(monthly_pnl.items())},
            "weekly_pocket_by_year": {y: round(float(np.mean(v)), 2) for y, v in sorted(tmp.items())},
            "weeks": wk_series}


def main():
    book = L67.with_streak(L67.load_book(RES / "v65_champion43_book.csv"))
    refs = json.loads((RES / "v67_shredder.json").read_text())
    out = {"crosstab": crosstab(book), "systems": {}, "segments": {}}
    print("CROSSTAB wide score2 streak1:", out["crosstab"]["wide|score2|streak1"],
          "| streak>=2:", out["crosstab"]["wide|score2|streak>=2"], flush=True)
    for sysname in CAPS68:
        out["systems"][sysname] = {}
        for plan in PLANS:
            out["systems"][sysname][plan] = {}
            for cap in (100.0, 300.0, 500.0):
                r = simulate(book, sysname, cap, plan)
                keep = {k: v for k, v in r.items() if k not in ("weeks", "monthly_pnl")}
                if plan in ("weekly40", "salary"):
                    keep["monthly_pnl"] = r["monthly_pnl"]; keep["weeks"] = r["weeks"]
                out["systems"][sysname][plan][str(int(cap))] = keep
                print(sysname, plan, int(cap), r["pocket"], r["final_active"], r["wealth"], r["maxdd_pct"], flush=True)
    for s in ("v67_shredder", "v67_beast", "v61_turbo", "fixed2", "fixed3"):
        out["systems"][s] = refs["systems"][s]
    allsys = list(CAPS68) + ["v67_shredder", "v67_beast", "v61_turbo", "fixed2", "fixed3"]
    for name, wins in (("OOS23_AugSep2023", ["OOS23"]), ("OOS24_Apr2024", ["OOS24"]),
                       ("NOV26", ["NOV26"]), ("BTC22_AprAug2022", ["BTC22"]),
                       ("BTC22B_SepDec2022", ["BTC22B"])):
        sb = L67.with_streak(pd.concat([L67.segment_book(w) for w in wins], ignore_index=True))
        out["segments"][name] = {"n": int(len(sb)), "net_1x": round(float(sb.net_pnl.sum()), 2)}
        for sysname in allsys:
            r = simulate(sb, sysname, 100.0, "salary")
            out["segments"][name][sysname] = {"pocket": r["pocket"], "final": r["final_active"],
                                              "maxdd_pct": r["maxdd_pct"], "rejected": r["rejected"]}
        print("SEG", name, out["segments"][name]["n"], flush=True)
    (RES / "v68_sniper.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print("written v68_sniper.json")


if __name__ == "__main__":
    main()
