#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_v67_shredder.py -- Phase 1 anatomy of the hidden 1.0x brake +
Phase 2/3: v67_shredder / v67_beast / v67_beast_shielded sizing brains
(Zero Butterfly on the frozen k1_bi_anchored 43m book + OOS/BTC22 books
rebuilt from saved engine checkpoints, chrono seat, no engine re-run)
x harvest plans (salary / weekly40 / weekly25 / ramp15->50).
Outputs results/v67_shredder.json + reconstructed segment books.
Liquidation note: isolated margin, per-trade structural loss is capped
at cap_pct (<=3.5%) of balance by construction; liquidation needs a
~100%/lev adverse move vs the stop at risk_pct (<=~1%) -> 0.0%."""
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

# ---------------------------------------------------------------- brains
# grade keys: DEF (streak>=1) | BASE (streak0, score<=1) | B(2) | A(3) | A+(>=4)
BRAINS67 = {
    "v67_shredder": {"DEF": (1.0, 0.010), "BASE": (2.2, 0.022), "B": (3.0, 0.026),
                     "A": (3.8, 0.030), "A+": (4.5, 0.033)},
    "v67_beast": {"DEF": (1.0, 0.010), "BASE": (2.5, 0.025), "B": (3.3, 0.028),
                  "A": (4.2, 0.032), "A+": (5.0, 0.035)},
    "v67_beast_shielded": {"DEF": (1.0, 0.010), "BASE": (2.5, 0.025), "B": (3.3, 0.028),
                           "A": (4.2, 0.032), "A+": (5.0, 0.035)},
    "v61_turbo": {"C": (1.0, 0.010), "B": (2.2, 0.022), "A": (3.2, 0.028), "A+": (4.0, 0.032)},
    "fixed2": {"*": (2.0, 0.025)},
    "fixed3": {"*": (3.0, 0.032)},
}


def grade67(tr, streak, system):
    sc = R.score5(tr)
    if system in BRAINS67 and "DEF" in BRAINS67[system]:
        if streak >= 1:
            return "DEF", sc
        if sc <= 1:
            return "BASE", sc
        if sc == 2:
            return "B", sc
        if sc == 3:
            return "A", sc
        return "A+", sc
    if system == "v61_turbo":
        return R.grade61(tr, streak)
    return "*", sc


# ---------------------------------------------------------------- books
def load_book(p):
    d = pd.read_csv(p)
    for c in ("entry_time", "exit_time"):
        d[c] = pd.to_datetime(d[c], utc=True, format="mixed")
    return d.sort_values("entry_time").reset_index(drop=True)


def segment_book(win):
    """Rebuild chrono-seat merged book from saved v65 checkpoints."""
    frames = []
    for suf, side in (("kA_L", "LONG"), ("kA_S", "SHORT")):
        p = RES / "v65_resim" / f"base__{suf}__{win}__b0.csv"
        d = pd.read_csv(p)
        d["side"] = side
        frames.append(d)
    all_ = pd.concat(frames, ignore_index=True)
    for c in ("entry_time", "exit_time"):
        all_[c] = pd.to_datetime(all_[c], utc=True, format="mixed")
    all_ = all_.sort_values("entry_time")
    acc, last = [], None
    for _, tr in all_.iterrows():
        if last is None or tr.entry_time >= last:
            acc.append(tr); last = tr.exit_time
    return pd.DataFrame(acc).sort_values("entry_time").reset_index(drop=True)


def with_streak(d):
    """Attach entry-time real_loss_streak + score (causal, entry order)."""
    d = d.sort_values("entry_time").reset_index(drop=True)
    streak, scs, sts = 0, [], []
    for tr in d.itertuples():
        sts.append(streak); scs.append(R.score5(tr))
        streak = streak + 1 if float(tr.R) <= -0.50 else 0
    d["streak_at_entry"] = sts; d["score"] = scs
    return d


# ---------------------------------------------------------------- anatomy
def seg_stats(s):
    if not len(s):
        return {"n": 0}
    w, l = s[s.net_pnl > 0], s[s.net_pnl < 0]
    return {"n": int(len(s)), "wr": round(float((s.R > 0).mean() * 100), 1),
            "pf": round(float(w.net_pnl.sum() / -l.net_pnl.sum()), 3) if len(l) and l.net_pnl.sum() < 0 else 0.0,
            "net_1x": round(float(s.net_pnl.sum()), 2),
            "R5": int((s.R >= 5).sum()), "R10": int((s.R >= 10).sum())}


def anatomy(d):
    out = {}
    clean = d[d.streak_at_entry == 0]; post = d[d.streak_at_entry >= 1]
    out["clean_vs_post"] = {"streak0": seg_stats(clean), "streak>=1": seg_stats(post)}
    out["clean_by_risk"] = {
        "0.20<=risk<0.30": seg_stats(clean[(clean.risk_pct >= 0.20) & (clean.risk_pct < 0.30)]),
        "risk>=0.30": seg_stats(clean[clean.risk_pct >= 0.30]),
        "risk<0.20 (context)": seg_stats(clean[clean.risk_pct < 0.20])}
    out["by_score"] = {}
    for name, sub in (("streak0", clean), ("streak>=1", post)):
        out["by_score"][name] = {}
        for lab, m in (("0", sub.score == 0), ("1", sub.score == 1), ("2", sub.score == 2),
                       ("3", sub.score == 3), (">=4", sub.score >= 4)):
            out["by_score"][name][lab] = seg_stats(sub[m])
    trapped = clean[(clean.risk_pct < 0.30) | (clean.score <= 1)]   # grade61 -> C (1.0x)
    out["trapped_at_1x_clean"] = seg_stats(trapped)
    out["trapped_at_1x_clean"]["of_clean_pct"] = round(len(trapped) / max(len(clean), 1) * 100, 1)
    free = clean[(clean.risk_pct >= 0.30) & (clean.score >= 2)]
    out["clean_and_free"] = seg_stats(free)
    return out


# ---------------------------------------------------------------- simulator
PLANS = ("salary", "weekly40", "weekly25", "ramp")


def simulate(d, system, cap0=100.0, plan="salary", enforce_min=True):
    d = d.sort_values("entry_time").reset_index(drop=True)
    caps = BRAINS67[system]
    shielded = system == "v67_beast_shielded"
    cash = cap0; pocket = 0.0; streak = 0
    peak = cap0; maxdd = 0.0
    period_key = None; period_start = cap0
    weeks = {}; monthly_pnl = {}; rows = []

    def sweep(frac, key):
        nonlocal cash, pocket, peak, period_start
        wd = 0.0
        if plan == "salary":
            wd = max(0.0, cash - cap0)
        else:
            f = frac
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
            sweep({"salary": 1.0, "weekly40": 0.40, "weekly25": 0.25, "ramp": None}[plan], period_key)
        if period_key != key:
            period_key = key
            if plan != "salary":
                weeks.setdefault(key, {"start": cash, "pnl": 0.0, "swept": 0.0})
        g, sc = grade67(tr, streak, system)
        lev, cap_pct = caps["*"] if "*" in caps else caps[g]
        if shielded:
            dd_now = (peak - cash) / peak if peak > 0 else 0.0
            if dd_now > 0.05:
                lev *= 0.65; cap_pct *= 0.65
        unit = float(tr.net_pnl) / float(tr.notional) if float(tr.notional) > 0 else 0.0
        notional = cash * lev / (1.0 + lev * FCOST)
        maxn = cash * cap_pct / max(float(tr.risk_pct) / 100.0 + 2 * FCOST, 1e-9)
        notional = min(notional, maxn)
        if enforce_min:
            sym, px = A62.real_price(tr)
            if notional < A62.min_notional(sym, px):
                rows.append({"exit_time": tr.exit_time, "pnl": 0.0, "bal_before": cash,
                             "grade": g, "rejected": True})
                continue
        pnl = notional * unit
        rows.append({"exit_time": tr.exit_time, "pnl": pnl, "bal_before": cash,
                     "grade": g, "rejected": False})
        cash += pnl
        monthly_pnl[ym] = monthly_pnl.get(ym, 0.0) + pnl
        if plan != "salary" and key in weeks:
            weeks[key]["pnl"] += pnl
        peak = max(peak, cash)
        maxdd = max(maxdd, (peak - cash) / peak if peak > 0 else 0.0)
        streak = streak + 1 if float(tr.R) <= -0.50 else 0
    if period_key is not None:
        sweep({"salary": 1.0, "weekly40": 0.40, "weekly25": 0.25, "ramp": None}[plan], period_key)

    f = pd.DataFrame(rows)
    wk_series = []
    for k in sorted(weeks):
        wk_series.append({"week": k, "start": round(weeks[k]["start"], 2),
                          "pnl": round(weeks[k]["pnl"], 2), "swept": round(weeks[k]["swept"], 2),
                          "end": round(weeks[k]["start"] + weeks[k]["pnl"] - weeks[k]["swept"], 2)})
    wk_pnl = f.assign(wk=f.exit_time.dt.strftime("%G-W%V")).groupby("wk").pnl.sum() if len(f) else pd.Series(dtype=float)
    worst, worst_pct = 0.0, 0.0
    if len(f):
        v = f.pnl.values; bb = f.bal_before.values
        for i in range(len(v) - 3):
            s4 = float(np.sum(v[i:i + 4]))
            if s4 < worst:
                worst, worst_pct = s4, (s4 / bb[i] * 100 if bb[i] > 0 else 0.0)
    acc = f[~f.rejected] if len(f) else f
    def avg_by_year(series: dict):
        by = {}
        for k, v in series.items():
            by.setdefault(k[:4], []).append(v)
        return {y: round(float(np.mean(v)), 2) for y, v in sorted(by.items())}
    weekly_pocket_by_year = {}
    if wk_series:
        tmp = {}
        for r in wk_series:
            tmp.setdefault(r["week"][:4], []).append(r["swept"])
        weekly_pocket_by_year = {y: round(float(np.mean(v)), 2) for y, v in sorted(tmp.items())}
    return {"system": system, "plan": plan, "cap": cap0,
            "pocket": round(pocket, 2), "final_active": round(cash, 2),
            "wealth": round(pocket + cash, 2), "maxdd_pct": round(maxdd * 100, 1),
            "avg_month_pnl": round(float(np.mean(list(monthly_pnl.values()))), 2) if monthly_pnl else 0.0,
            "avg_week_pnl": round(float(wk_pnl.mean()), 2) if len(wk_pnl) else 0.0,
            "worst4": round(float(worst), 2), "worst4_pct": round(float(worst_pct), 1),
            "rejected": int((f.rejected).sum()) if len(f) else 0,
            "monthly_pnl": {k: round(v, 2) for k, v in sorted(monthly_pnl.items())},
            "weekly_pocket_by_year": weekly_pocket_by_year,
            "weeks": wk_series}


def main():
    book = with_streak(load_book(RES / "v65_champion43_book.csv"))
    out = {"anatomy": anatomy(book), "systems": {}, "segments": {}}
    print("ANATOMY", json.dumps(out["anatomy"], ensure_ascii=False), flush=True)
    systems = ["v67_shredder", "v67_beast", "v67_beast_shielded", "v61_turbo", "fixed2", "fixed3"]
    for sysname in systems:
        out["systems"][sysname] = {}
        for plan in PLANS:
            out["systems"][sysname][plan] = {}
            for cap in (100.0, 300.0, 500.0):
                r = simulate(book, sysname, cap, plan)
                keep = {k: v for k, v in r.items() if k not in ("weeks", "monthly_pnl")}
                if plan in ("weekly40", "salary"):
                    keep["monthly_pnl"] = r["monthly_pnl"]; keep["weeks"] = r["weeks"]
                out["systems"][sysname][plan][str(int(cap))] = keep
                print(sysname, plan, int(cap), "pocket", r["pocket"], "final", r["final_active"],
                      "wealth", r["wealth"], "dd", r["maxdd_pct"], "rej", r["rejected"], flush=True)
    segs = {}
    for name, wins in (("OOS23_AugSep2023", ["OOS23"]), ("OOS24_Apr2024", ["OOS24"]),
                       ("NOV26", ["NOV26"]), ("BTC22_AprAug2022", ["BTC22"]),
                       ("BTC22B_SepDec2022", ["BTC22B"])):
        segs[name] = pd.concat([segment_book(w) for w in wins], ignore_index=True)
    for name, sb in segs.items():
        sb = with_streak(sb)
        out["segments"][name] = {"n": int(len(sb)), "net_1x": round(float(sb.net_pnl.sum()), 2)}
        for sysname in systems:
            r = simulate(sb, sysname, 100.0, "salary")
            out["segments"][name][sysname] = {"pocket": r["pocket"], "final": r["final_active"],
                                              "maxdd_pct": r["maxdd_pct"], "rejected": r["rejected"]}
        print("SEG", name, out["segments"][name], flush=True)
    (RES / "v67_shredder.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print("written v67_shredder.json")


if __name__ == "__main__":
    main()
