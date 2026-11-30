"""lab_v70_sniper.py -- v70 Causal State Expectancy Law & Trap-Skipper (Zero Butterfly).
classify_v70(risk_pct, score, streak): ZERO_TRAP | narrow: NARROW_BASE/STOP_HUNT_TRAP/COIL_SNIPER |
wide: B/CAUTIOUS_B/SPRING_SNIPER/STOP_HUNT_TRAP/A/A_PLUS by (score, streak state).
streak ALWAYS updates from original engine R (0.0x skipped traps included), so a skipped
trap that loses in shadow advances streak and arms COIL_SNIPER/SPRING_SNIPER with real money.
Brains: v70_sniper | v70_sniper_turbo | v70_smart_shielded (selective brake, ELITE_RECOVERY
kept strong) | v70_trap_skipper_turbo (0.0x for ZERO_TRAP+STOP_HUNT_TRAP) |
v70_trap_skipper_shielded (skip + selective brake). Refs: v69 x4, v68 x3, v67_beast,
v61_turbo, fixed2, fixed3 re-run through this simulator for metric parity."""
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
import lab_v68_sniper as L68
import lab_v69_sniper as L69

RES = HERE / "results"
FCOST = 0.0004
PLANS = ("salary", "weekly40", "weekly25", "ramp")

CAPS70 = {
    "v70_sniper": {"ZERO_TRAP": (1.0, 0.010), "STOP_HUNT_TRAP": (1.0, 0.010), "NARROW_BASE": (1.0, 0.010),
                   "CAUTIOUS_B": (1.5, 0.018), "COIL_SNIPER": (2.2, 0.020), "B": (2.5, 0.024),
                   "SPRING_SNIPER": (2.5, 0.024), "A": (4.0, 0.032), "A_PLUS": (4.5, 0.035)},
    "v70_sniper_turbo": {"ZERO_TRAP": (1.0, 0.010), "STOP_HUNT_TRAP": (1.0, 0.010), "NARROW_BASE": (1.0, 0.010),
                         "CAUTIOUS_B": (1.6, 0.018), "COIL_SNIPER": (2.5, 0.022), "B": (2.8, 0.026),
                         "SPRING_SNIPER": (2.8, 0.026), "A": (4.5, 0.034), "A_PLUS": (5.0, 0.035)},
    "v70_smart_shielded": {"ZERO_TRAP": (1.0, 0.010), "STOP_HUNT_TRAP": (1.0, 0.010), "NARROW_BASE": (1.0, 0.010),
                           "CAUTIOUS_B": (1.6, 0.018), "COIL_SNIPER": (2.5, 0.022), "B": (2.8, 0.026),
                           "SPRING_SNIPER": (2.8, 0.026), "A": (4.5, 0.034), "A_PLUS": (5.0, 0.035)},
    "v70_trap_skipper_turbo": {"ZERO_TRAP": (1.0, 0.010), "STOP_HUNT_TRAP": (1.0, 0.010), "NARROW_BASE": (1.0, 0.010),
                               "CAUTIOUS_B": (1.6, 0.018), "COIL_SNIPER": (2.5, 0.022), "B": (2.8, 0.026),
                               "SPRING_SNIPER": (2.8, 0.026), "A": (4.5, 0.034), "A_PLUS": (5.0, 0.035)},
    "v70_trap_skipper_shielded": {"ZERO_TRAP": (1.0, 0.010), "STOP_HUNT_TRAP": (1.0, 0.010), "NARROW_BASE": (1.0, 0.010),
                                  "CAUTIOUS_B": (1.6, 0.018), "COIL_SNIPER": (2.5, 0.022), "B": (2.8, 0.026),
                                  "SPRING_SNIPER": (2.8, 0.026), "A": (4.5, 0.034), "A_PLUS": (5.0, 0.035)},
}
ELITE_RECOVERY = {"COIL_SNIPER", "SPRING_SNIPER", "A", "A_PLUS"}
SKIP_SET = {"ZERO_TRAP", "STOP_HUNT_TRAP"}
SMART_SYSTEMS = {"v70_smart_shielded", "v70_trap_skipper_shielded"}
SHADOW_SYSTEMS = {"v69_shadow_sniper", "v70_trap_skipper_turbo", "v70_trap_skipper_shielded"}
BRAKED_SYSTEMS = {"v69_sniper_shielded", "v69_shadow_sniper", "v68_sniper_shielded"}


def classify_v70(risk_pct: float, score: int, streak: int) -> str:
    """Causal State Expectancy Law (entry-time only)."""
    if score <= 0:
        return "ZERO_TRAP"
    if risk_pct < 0.30:  # narrow
        if streak == 0:
            return "NARROW_BASE" if score == 1 else "STOP_HUNT_TRAP"
        return "NARROW_BASE" if score == 1 else "COIL_SNIPER"
    # wide
    if score == 3:
        return "A"
    if score >= 4:
        return "A_PLUS"
    if score == 1:
        return "B" if streak == 0 else ("STOP_HUNT_TRAP" if streak == 1 else "SPRING_SNIPER")
    # score == 2
    return "B" if streak == 0 else ("CAUTIOUS_B" if streak == 1 else "STOP_HUNT_TRAP")


def grade69(tr, streak, system):
    """(class, score): v70 -> classify_v70; v69 refs -> L69; else L68/L67."""
    sc = R.score5(tr)
    if system in CAPS70:
        return classify_v70(float(tr.risk_pct), sc, streak), sc
    if system in L69.CAPS69:
        return L69.grade69(tr, streak, system)
    return L68.grade68(tr, streak, system)


def caps_of(system):
    if system in CAPS70:
        return CAPS70[system]
    if system in L69.CAPS69:
        return L69.CAPS69[system]
    if system in L68.CAPS68:
        return L68.CAPS68[system]
    return L67.BRAINS67[system]


def simulate(d, system, cap0=100.0, plan="salary", enforce_min=True):
    d = d.sort_values("entry_time").reset_index(drop=True)
    caps = caps_of(system)
    braked = system in BRAKED_SYSTEMS
    graduated = system in ("v69_sniper_shielded", "v69_shadow_sniper")
    cash = cap0; pocket = 0.0; streak = 0; peak = cap0; maxdd = 0.0
    period_key = None; period_start = cap0; weeks = {}; monthly_pnl = {}; rows = []
    grade_pnl = {}; frozen = False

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
        g, sc = grade69(tr, streak, system)
        lev, cap_pct = caps["*"] if "*" in caps else caps[g]
        dd_now = (peak - cash) / peak if peak > 0 else 0.0
        if system in SMART_SYSTEMS:
            elite = g in ELITE_RECOVERY
            if dd_now >= 0.075:
                if elite: lev *= 0.65; cap_pct *= 0.65
                else: lev = max(lev * 0.50, 1.0); cap_pct = max(cap_pct * 0.50, 0.010)
            elif dd_now >= 0.04:
                if elite: lev *= 0.90; cap_pct *= 0.90
                else: lev = max(lev * 0.65, 1.0); cap_pct = max(cap_pct * 0.65, 0.010)
        elif braked:
            if graduated:
                if dd_now >= 0.08:
                    frozen = True
                elif dd_now < 0.04:
                    frozen = False
                if dd_now >= 0.08:
                    lev *= 0.50; cap_pct *= 0.50
                elif dd_now >= 0.04:
                    lev *= 0.70; cap_pct *= 0.70
                if frozen and g in ("ZERO", "POST_STOP_WEAK"):
                    lev, cap_pct = 0.5, 0.005
            elif dd_now > 0.05:
                lev *= 0.65; cap_pct *= 0.65
        shadow = (system in SHADOW_SYSTEMS and g in SKIP_SET) or (system == "v69_shadow_sniper" and g in ("ZERO", "POST_STOP_WEAK"))
        unit = float(tr.net_pnl) / float(tr.notional) if float(tr.notional) > 0 else 0.0
        notional = min(cash * lev / (1.0 + lev * FCOST),
                       cash * cap_pct / max(float(tr.risk_pct) / 100.0 + 2 * FCOST, 1e-9))
        rejected = False
        if enforce_min and not shadow:
            sym, px = A62.real_price(tr)
            rejected = notional < A62.min_notional(sym, px)
        pnl = 0.0 if (shadow or rejected) else notional * unit
        executed = not shadow and not rejected
        rows.append({"exit_time": tr.exit_time, "pnl": pnl, "bal_before": cash,
                     "grade": g, "executed": executed, "shadow": shadow, "rejected": rejected})
        if executed:
            grade_pnl[g] = grade_pnl.get(g, 0.0) + pnl
            cash += pnl; monthly_pnl[ym] = monthly_pnl.get(ym, 0.0) + pnl
            if plan != "salary" and key in weeks:
                weeks[key]["pnl"] += pnl
            peak = max(peak, cash); maxdd = max(maxdd, (peak - cash) / peak if peak > 0 else 0.0)
        # streak ALWAYS from original engine R (rejected/shadow included)
        streak = streak + 1 if float(tr.R) <= -0.50 else 0
    if period_key is not None:
        sweep(period_key)
    f = pd.DataFrame(rows)
    ex = f[f.executed] if len(f) else f
    wk_series = [{"week": k, "start": round(weeks[k]["start"], 2), "pnl": round(weeks[k]["pnl"], 2),
                  "swept": round(weeks[k]["swept"], 2),
                  "end": round(weeks[k]["start"] + weeks[k]["pnl"] - weeks[k]["swept"], 2)}
                 for k in sorted(weeks)]
    wk_pnl = ex.assign(wk=ex.exit_time.dt.strftime("%G-W%V")).groupby("wk").pnl.sum() if len(ex) else pd.Series(dtype=float)
    worst, worst_pct = 0.0, 0.0; max_lose = 0; run = 0
    if len(ex):
        v = ex.pnl.values; bb = ex.bal_before.values
        for x in v:
            run = run + 1 if x < 0 else 0; max_lose = max(max_lose, run)
        for i in range(len(v) - 3):
            s4 = float(np.sum(v[i:i + 4]))
            if s4 < worst:
                worst, worst_pct = s4, (s4 / bb[i] * 100 if bb[i] > 0 else 0.0)
    all_months = sorted({str(t)[:7] for t in d.exit_time}) if len(d) else []
    prof = sum(1 for m in all_months if monthly_pnl.get(m, 0.0) > 0)
    tmp = {}
    for r in wk_series:
        tmp.setdefault(r["week"][:4], []).append(r["swept"])
    return {"system": system, "plan": plan, "cap": cap0, "pocket": round(pocket, 2),
            "final_active": round(cash, 2), "wealth": round(pocket + cash, 2),
            "maxdd_pct": round(maxdd * 100, 1),
            "avg_month_pnl": round(float(np.mean(list(monthly_pnl.values()))), 2) if monthly_pnl else 0.0,
            "avg_week_pnl": round(float(wk_pnl.mean()), 2) if len(wk_pnl) else 0.0,
            "worst4": round(float(worst), 2), "worst4_pct": round(float(worst_pct), 1),
            "max_lose_streak": int(max_lose),
            "executed": int(len(ex)), "shadow": int(f.shadow.sum()) if len(f) else 0,
            "rejected": int(f.rejected.sum()) if len(f) else 0,
            "executed_wr": round(float((ex.pnl > 0).mean() * 100), 1) if len(ex) else 0.0,
            "profitable_months": f"{prof}/{len(all_months)}",
            "profitable_months_pct": round(prof / max(len(all_months), 1) * 100, 1),
            "grade_pnl": {k: round(v, 2) for k, v in sorted(grade_pnl.items())},
            "monthly_pnl": {k: round(v, 2) for k, v in sorted(monthly_pnl.items())},
            "weekly_pocket_by_year": {y: round(float(np.mean(v)), 2) for y, v in sorted(tmp.items())},
            "weeks": wk_series}


def class_anatomy(book):
    b = book.copy()
    b["cls"] = [classify_v70(float(t.risk_pct), int(t.score), int(t.streak_at_entry)) for t in b.itertuples()]
    return {c: L67.seg_stats(b[b.cls == c]) for c in
            ("ZERO_TRAP", "STOP_HUNT_TRAP", "NARROW_BASE", "COIL_SNIPER", "B", "CAUTIOUS_B", "SPRING_SNIPER", "A", "A_PLUS")}


SYSTEMS69 = list(CAPS70)
REFS = ["v69_sniper", "v69_sniper_turbo", "v69_sniper_shielded", "v69_shadow_sniper", "v68_sniper", "v68_sniper_turbo", "v68_sniper_shielded", "v67_beast", "v61_turbo", "fixed2", "fixed3"]


def main():
    book = L67.with_streak(L67.load_book(RES / "v65_champion43_book.csv"))
    out = {"classes": class_anatomy(book), "systems": {}, "segments": {}}
    print("CLASSES", json.dumps(out["classes"], ensure_ascii=False), flush=True)
    for sysname in SYSTEMS69 + REFS:
        out["systems"][sysname] = {}
        for plan in PLANS:
            out["systems"][sysname][plan] = {}
            for cap in (100.0, 300.0, 500.0):
                r = simulate(book, sysname, cap, plan)
                keep = {k: v for k, v in r.items() if k not in ("weeks", "monthly_pnl")}
                if plan in ("weekly40", "salary"):
                    keep["monthly_pnl"] = r["monthly_pnl"]; keep["weeks"] = r["weeks"]
                out["systems"][sysname][plan][str(int(cap))] = keep
                print(sysname, plan, int(cap), "pocket", r["pocket"], "wealth", r["wealth"],
                      "dd", r["maxdd_pct"], "exec", r["executed"], "wr", r["executed_wr"],
                      "months", r["profitable_months"], "lstreak", r["max_lose_streak"], flush=True)
    for name, wins in (("OOS23_AugSep2023", ["OOS23"]), ("OOS24_Apr2024", ["OOS24"]),
                       ("NOV26", ["NOV26"]), ("BTC22_AprAug2022", ["BTC22"]),
                       ("BTC22B_SepDec2022", ["BTC22B"])):
        sb = L67.with_streak(pd.concat([L67.segment_book(w) for w in wins], ignore_index=True))
        out["segments"][name] = {"n": int(len(sb)), "net_1x": round(float(sb.net_pnl.sum()), 2)}
        for sysname in SYSTEMS69 + REFS:
            r = simulate(sb, sysname, 100.0, "salary")
            out["segments"][name][sysname] = {"pocket": r["pocket"], "final": r["final_active"],
                                              "maxdd_pct": r["maxdd_pct"], "executed": r["executed"],
                                              "shadow": r["shadow"], "executed_wr": r["executed_wr"],
                                              "profitable_months": r["profitable_months"]}
        print("SEG", name, out["segments"][name]["n"], flush=True)
    (RES / "v70_sniper.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print("written v70_sniper.json")


if __name__ == "__main__":
    main()
