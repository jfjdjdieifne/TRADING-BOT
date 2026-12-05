#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_v71_pareto_runner.py -- Pareto architectures over the v71 ratchet.
Isolated: reads champion/segment books + raw 5m only; no v68-v70 edits.
Canonical streak isolation: streak ALWAYS from original engine R.

A1 Wide Anti-Roundtrip Shield: MFE>=3 -> floor +0.25R; MFE>=8 -> +1.50R
   (full exit at floor, floor armed at bar close, live from next bar).
A2 Scale-Out Climax + Free Runner: resting limits fill intrabar:
   25% at +3R (runner floor 0.0R), +25% at +8R (runner floor +0.5R),
   remainder rides the ORIGINAL engine exit. Floors live from next bar.
A3 Light hybrid: 20% at +3R (floor +0.15R), +20% at +8R (floor +1.5R).
A4 Anatomy: for MFE>=8 trades, monsters (final R>=15) vs roundtrips
   (final R<=0): deepest pullback after first +8R touch (R and % of
   running peak), to see which floor would have kept the monsters."""
import sys, json
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lab_v67_shredder as L67
import lab_v70_sniper as L70
import lab_v71_forensic_test as F71

CAPS = L70.CAPS70["v70_trap_skipper_turbo"]
FC = 0.0004


def walk(tr):
    """Return bar arrays + geometry for one trade (entry..orig exit)."""
    sym = tr.symbol.replace("_5m", "")
    t, o, h, l, c = F71.load_sym(sym)
    e, s = F71.real_entry_stop(tr)
    dsgn = 1 if tr.side == "LONG" else -1
    risk = abs(e - s)
    i0 = int(np.searchsorted(t, np.datetime64(tr.entry_time)))
    i1 = int(np.searchsorted(t, np.datetime64(tr.exit_time)))
    if risk <= 0 or i0 >= len(t) or i1 <= i0: return None
    fav_h = ((h[i0:i1] - e) if dsgn > 0 else (e - l[i0:i1])) / risk
    fav_l = ((l[i0:i1] - e) if dsgn > 0 else (e - h[i0:i1])) / risk
    return e, s, dsgn, risk, fav_h, fav_l


def arch_R(tr, arch):
    w = walk(tr)
    if w is None: return float(tr.R)
    e, s, dsgn, risk, fav_h, fav_l = w
    origR = float(tr.R)
    if arch == "A1":
        mfe = 0.0; floor_R = None
        for i in range(len(fav_h)):
            if floor_R is not None and fav_l[i] <= floor_R: return floor_R
            mfe = max(mfe, fav_h[i])
            nf = 1.5 if mfe >= 8 else (0.25 if mfe >= 3 else None)
            if nf is not None and (floor_R is None or nf > floor_R): floor_R = nf
        return origR
    # scale-out architectures: (gate1_frac, gate2_frac, floor1, floor2)
    g1, g2, fl1, fl2 = (0.25, 0.25, 0.0, 0.5) if arch == "A2" else (0.20, 0.20, 0.15, 1.5)
    remain = 1.0; banked = 0.0; stage = 0; floor_R = None
    for i in range(len(fav_h)):
        if floor_R is not None and fav_l[i] <= floor_R:
            return banked + remain * floor_R
        if stage == 0 and fav_h[i] >= 3.0:            # resting limit fills intrabar
            banked += g1 * 3.0; remain -= g1; stage = 1; floor_R = fl1
        elif stage == 1 and fav_h[i] >= 8.0:
            banked += g2 * 8.0; remain -= g2; stage = 2; floor_R = fl2
    return banked + remain * origR


def pullback_after_8(tr):
    w = walk(tr)
    if w is None: return None
    e, s, dsgn, risk, fav_h, fav_l = w
    mfe_path = np.maximum.accumulate(fav_h)
    if mfe_path.max() < 8: return None
    start = int(np.argmax(fav_h >= 8))
    peak = fav_h[start]; maxpb = 0.0
    for i in range(start, len(fav_h)):
        peak = max(peak, fav_h[i])
        maxpb = max(maxpb, peak - fav_l[i])
    return {"symbol": tr.symbol.replace("_5m", ""), "side": tr.side,
            "entry_time": str(tr.entry_time)[:16], "final_R": float(tr.R),
            "peak_R": float(mfe_path.max()), "max_pullback_R": round(float(maxpb), 2),
            "pullback_pct_of_peak": round(float(maxpb / mfe_path.max() * 100), 1)}


def prep(book):
    book = L67.with_streak(book).reset_index(drop=True)
    book["cls"] = [L70.classify_v70(float(t.risk_pct), int(t.score), int(t.streak_at_entry)) for t in book.itertuples()]
    return book


def simulate(book, arch=None, plan="salary"):
    rmap = {t.Index: arch_R(t, arch) for t in book.itertuples()} if arch else {}
    cash = 100.0; pocket = 0.0; peak = 100.0; maxdd = 0.0; streak = 0; pk = None
    ex = wins = 0; monthly = {}; lose_run = max_lose = 0; weeks = {}
    for t in book.itertuples():
        ym = str(t.exit_time)[:7]; wk = t.exit_time.strftime("%G-W%V")
        key = ym if plan == "salary" else wk
        if pk is not None and key != pk:
            if plan == "salary": wd = max(0.0, cash - 100.0)
            else: wd = 0.40 * max(0.0, cash - weeks.get(pk, {}).get("start", 100.0))
            pocket += wd; cash -= wd; peak = max(100.0, peak - wd)
        if key != pk and plan != "salary": weeks.setdefault(key, {"start": cash})
        pk = key
        g = L70.classify_v70(float(t.risk_pct), int(t.score), streak)
        if g not in L70.SKIP_SET:
            lev, cap = CAPS[g]
            unit = float(t.net_pnl) / float(t.notional) if float(t.notional) > 0 else 0.0
            notional = min(cash * lev / (1 + lev * FC), cash * cap / max(float(t.risk_pct) / 100 + 2 * FC, 1e-9))
            pnl = notional * unit
            if arch and abs(float(t.R)) > 0.05: pnl = pnl * rmap[t.Index] / float(t.R)
            cash += pnl; ex += 1; wins += 1 if pnl > 0 else 0
            lose_run = lose_run + 1 if pnl <= 0 else 0; max_lose = max(max_lose, lose_run)
            monthly[ym] = monthly.get(ym, 0) + pnl
            peak = max(peak, cash); maxdd = max(maxdd, (peak - cash) / peak if peak else 0)
        streak = streak + 1 if float(t.R) <= -0.5 else 0
    if plan != "salary" and pk is not None:
        wd = 0.40 * max(0.0, cash - weeks.get(pk, {}).get("start", 100.0)); pocket += wd; cash -= wd
    return {"wealth": round(pocket + cash, 2), "maxdd_pct": round(maxdd * 100, 1),
            "executed": ex, "wr": round(wins / ex * 100, 1) if ex else 0,
            "max_lose_streak": max_lose,
            "profitable_months": f"{sum(1 for v in monthly.values() if v>0)}/{len(monthly)}"}


def main():
    book = prep(L67.load_book(L67.RES / "v65_champion43_book.csv"))
    print("=== A4 ANATOMY: deepest pullback after first +8R (MFE>=8 trades) ===")
    pb = [pullback_after_8(t) for t in book.itertuples()]
    pb = pd.DataFrame([x for x in pb if x])
    mon = pb[pb.final_R >= 15]; rt = pb[pb.final_R <= 0]
    print(f"  MFE>=8 trades: {len(pb)} | monsters(final>=15R): {len(mon)} | roundtrips(final<=0): {len(rt)}")
    for nm, d in [("MONSTERS", mon), ("ROUNDTRIPS", rt)]:
        if len(d):
            print(f"  {nm:10} n={len(d):3} pullback_R: med={d.max_pullback_R.median():5.2f} p90={d.max_pullback_R.quantile(.9):6.2f} max={d.max_pullback_R.max():6.2f} | "
                  f"pullback%peak: med={d.pullback_pct_of_peak.median():5.1f} p90={d.pullback_pct_of_peak.quantile(.9):5.1f} max={d.pullback_pct_of_peak.max():5.1f}")
    print("  roundtrip examples:")
    for r in rt.itertuples(): print(f"    {r.symbol} {r.side} {r.entry_time} peak +{r.peak_R:.1f}R pullback {r.max_pullback_R:.1f}R -> final {r.final_R:+.2f}R")
    print("\n=== BOOK 43m ($100) ===")
    out = {}
    for label, arch, plan in [("BASE_salary", None, "salary"), ("BASE_weekly40", None, "weekly40"),
                              ("A1_salary", "A1", "salary"), ("A1_weekly40", "A1", "weekly40"),
                              ("A2_salary", "A2", "salary"), ("A2_weekly40", "A2", "weekly40"),
                              ("A3_salary", "A3", "salary"), ("A3_weekly40", "A3", "weekly40"),
                              ("A_prev_ratchet_ref", None, "salary")]:
        if label == "A_prev_ratchet_ref": continue
        r = simulate(book, arch, plan); out[label] = r
        print(f"  {label:16} wealth={r['wealth']:12.2f} DD={r['maxdd_pct']:4.1f}% WR={r['wr']:5.1f} exec={r['executed']} maxStreak={r['max_lose_streak']} months={r['profitable_months']}")
    print("  (ref) v71 prev ratchet salary: wealth=1296.40 DD=16.0% WR=62.0 months=38/43")
    print("\n=== SEGMENTS (net $100, salary-style) ===")
    for name, wins_ in [("OOS23", ["OOS23"]), ("OOS24", ["OOS24"]), ("NOV26", ["NOV26"]),
                        ("BTC22A", ["BTC22"]), ("BTC22B", ["BTC22B"])]:
        seg = prep(pd.concat([L67.segment_book(w) for w in wins_], ignore_index=True))
        cells = []
        for label, arch in [("BASE", None), ("A1", "A1"), ("A2", "A2"), ("A3", "A3")]:
            r = simulate(seg, arch); cells.append(f"{label}:{r['wealth']-100:+7.2f}/WR{r['wr']:.0f}")
        print(f"  {name:7} " + " | ".join(cells))
    seg = prep(L67.segment_book("NOV26"))
    wk = seg[(seg.entry_time >= "2026-11-07") & (seg.entry_time <= "2026-11-21 23:59")]
    print("\n=== TWO AUDIT WEEKS (Nov 7-21) ===")
    for label, arch in [("BASE", None), ("A1", "A1"), ("A2", "A2"), ("A3", "A3")]:
        r = simulate(wk, arch)
        print(f"  {label:5} net={r['wealth']-100:+7.2f} WR={r['wr']:.1f} exec={r['executed']}")
    (HERE / "results" / "v71_pareto.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print("\nsaved results/v71_pareto.json")


if __name__ == "__main__":
    main()
