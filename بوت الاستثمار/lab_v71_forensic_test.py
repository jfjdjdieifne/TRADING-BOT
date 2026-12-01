#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_v71_forensic_test.py -- ISOLATED forensic lab (auditor's 3 tests).
No v68/v69/v70 file is modified; this file only READS the champion book,
the segment books and the raw Binance 5m data.

Test A: causal MFE ratchet on 5m bars (floor armed at bar close when MFE
  first reaches a gate, effective from the NEXT bar; intrabar path after
  arming checked against the floor price). Floors: MFE>=3R -> +0.5R,
  MFE>=6R -> +3.0R, MFE>=8R -> +5.0R. Original engine exit kept if it
  comes first. Canonical streak isolation: streak ALWAYS from original R.
Test B: 2H Extreme Knife fingerprint at entry: range_pos_2h from the 24
  closed 5m bars before entry + previous-bar momentum against the trade
  and no rejection wick. Effect of 0.0x-shadowing knife trades.
Test C: A + B combined. Metrics: $100 salary sim (v70_trap_skipper_turbo
  caps), Executed WR, max lose streak, profitable months, segments."""
import sys, json
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lab_v67_shredder as L67
import lab_v70_sniper as L70

DATA = HERE / "data" / "binance_5m"
CAPS = L70.CAPS70["v70_trap_skipper_turbo"]
FC = 0.0004
_cache = {}


def load_sym(sym):
    if sym in _cache: return _cache[sym]
    fs = sorted((DATA / f"{sym}_5m").glob("*.csv.gz"))
    d = pd.concat([pd.read_csv(p, usecols=["Datetime", "Open", "High", "Low", "Close"]) for p in fs])
    d["t"] = pd.to_datetime(d.Datetime, utc=True)
    d = d.sort_values("t").reset_index(drop=True)
    _cache[sym] = (d.t.values, d.Open.values, d.High.values, d.Low.values, d.Close.values)
    return _cache[sym]


def real_entry_stop(tr):
    """Book stores some SHORT prices inverted; detect vs raw close."""
    t, o, h, l, c = load_sym(tr.symbol.replace("_5m", ""))
    i = int(np.searchsorted(t, np.datetime64(tr.entry_time)))
    e, s = float(tr.entry_price), float(tr.stop_price)
    if 0 <= i < len(c) and abs(e - c[max(i - 1, 0)]) / c[max(i - 1, 0)] > 0.05 and abs(1 / e - c[max(i - 1, 0)]) / c[max(i - 1, 0)] < 0.05:
        return 1 / e, 1 / s
    return e, s


def ratchet_R(tr):
    """Walk 5m bars entry->original exit; return ratcheted R (or orig R)."""
    sym = tr.symbol.replace("_5m", "")
    t, o, h, l, c = load_sym(sym)
    e, s = real_entry_stop(tr)
    dsgn = 1 if tr.side == "LONG" else -1
    risk = abs(e - s)
    if risk <= 0: return float(tr.R), False
    i0 = int(np.searchsorted(t, np.datetime64(tr.entry_time)))
    i1 = int(np.searchsorted(t, np.datetime64(tr.exit_time)))
    if i0 >= len(t) or i1 <= i0: return float(tr.R), False
    mfe = 0.0; floor_R = None
    for i in range(i0, min(i1, len(t))):
        if floor_R is not None:                      # armed from previous bar
            fpx = e + dsgn * floor_R * risk
            if (dsgn > 0 and l[i] <= fpx) or (dsgn < 0 and h[i] >= fpx):
                return floor_R, True
        fav = ((h[i] - e) if dsgn > 0 else (e - l[i])) / risk
        mfe = max(mfe, fav)                          # MFE known at bar close
        nf = None
        if mfe >= 8: nf = 5.0
        elif mfe >= 6: nf = 3.0
        elif mfe >= 3: nf = 0.5
        if nf is not None and (floor_R is None or nf > floor_R): floor_R = nf
    return float(tr.R), False


def knife_flag(tr):
    sym = tr.symbol.replace("_5m", "")
    t, o, h, l, c = load_sym(sym)
    i = int(np.searchsorted(t, np.datetime64(tr.entry_time)))
    if i < 25: return False, np.nan
    e, s = real_entry_stop(tr)
    lo, hi = l[i - 24:i].min(), h[i - 24:i].max()
    pos = (e - lo) / max(hi - lo, 1e-12)
    po, pc, ph, pl = o[i - 1], c[i - 1], h[i - 1], l[i - 1]
    rng = max(ph - pl, 1e-12)
    if tr.side == "LONG":
        against = pc < po
        no_wick = (min(po, pc) - pl) / rng < 0.25
        return bool(pos <= 0.05 and against and no_wick), pos
    against = pc > po
    no_wick = (ph - max(po, pc)) / rng < 0.25
    return bool(pos >= 0.95 and against and no_wick), pos


def prep(book):
    book = L67.with_streak(book).reset_index(drop=True)
    book["cls"] = [L70.classify_v70(float(t.risk_pct), int(t.score), int(t.streak_at_entry)) for t in book.itertuples()]
    return book


def simulate(book, use_ratchet=False, use_knife=False, label=""):
    rmap, kmap = {}, {}
    if use_ratchet or use_knife:
        for t in book.itertuples():
            if use_ratchet: rmap[t.Index] = ratchet_R(t)
            if use_knife: kmap[t.Index] = knife_flag(t)
    cash = 100.0; pocket = 0.0; peak = 100.0; maxdd = 0.0; streak = 0; pk = None
    ex = wins = 0; monthly = {}; lose_run = max_lose = 0; touched = 0
    for t in book.itertuples():
        ym = str(t.exit_time)[:7]
        if pk is not None and ym != pk:
            wd = max(0.0, cash - 100.0); pocket += wd; cash -= wd; peak = max(100.0, peak - wd)
        pk = ym
        g = L70.classify_v70(float(t.risk_pct), int(t.score), streak)
        if g not in L70.SKIP_SET:
            shadow = use_knife and kmap.get(t.Index, (False,))[0]
            if not shadow:
                lev, cap = CAPS[g]
                unit = float(t.net_pnl) / float(t.notional) if float(t.notional) > 0 else 0.0
                notional = min(cash * lev / (1 + lev * FC), cash * cap / max(float(t.risk_pct) / 100 + 2 * FC, 1e-9))
                pnl = notional * unit
                if use_ratchet:
                    nr, hit = rmap[t.Index]
                    if hit and abs(float(t.R)) > 0.05:
                        pnl = pnl * nr / float(t.R); touched += 1
                cash += pnl; ex += 1; wins += 1 if pnl > 0 else 0
                lose_run = lose_run + 1 if pnl <= 0 else 0; max_lose = max(max_lose, lose_run)
                monthly[ym] = monthly.get(ym, 0) + pnl
                peak = max(peak, cash); maxdd = max(maxdd, (peak - cash) / peak if peak else 0)
        streak = streak + 1 if float(t.R) <= -0.5 else 0     # canonical isolation
    return {"label": label, "wealth": round(pocket + cash, 2), "pocket": round(pocket, 2),
            "maxdd_pct": round(maxdd * 100, 1), "executed": ex, "wr": round(wins / ex * 100, 1) if ex else 0,
            "max_lose_streak": max_lose, "profitable_months": f"{sum(1 for v in monthly.values() if v>0)}/{len(monthly)}",
            "ratchet_fired": touched}


def main():
    book = prep(L67.load_book(L68_RES := L67.RES / "v65_champion43_book.csv"))
    # --- Test B fingerprint distribution first (cheap, all trades) ---
    flags = [knife_flag(t) for t in book.itertuples()]
    book["knife"] = [f[0] for f in flags]; book["pos2h"] = [f[1] for f in flags]
    print("=== Test B: 2H Extreme Knife fingerprint (all 1,623) ===")
    for nm, d in [("KNIFE", book[book.knife]), ("NOT-knife", book[~book.knife])]:
        w = d[d.R > 0]
        print(f"  {nm:10} n={len(d):4} WR={(d.R>0).mean()*100:5.1f} avgR={d.R.mean():+.3f} "
              f"netR={d.R.sum():+8.1f} instant-death(MFE<0.2)={(d.mfe_R<0.2).mean()*100:5.1f}%")
    kd = book[book.knife]
    print(f"  knife losers share: {(kd.R<=-0.5).mean()*100:.1f}% of knife are losers; "
          f"knife = {len(kd)/len(book)*100:.1f}% of all trades, {(kd.R<=-0.5).sum()}/{int((book.R<=-0.5).sum())} of all losers")
    print("\n=== Book $100 salary sims (canonical streak isolation ON) ===")
    res = {}
    for label, ur, uk in [("BASE v70_trap_skipper_turbo", False, False),
                          ("A_ratchet_only", True, False),
                          ("B_knife_shadow_only", False, True),
                          ("C_ratchet+knife", True, True)]:
        r = simulate(book, ur, uk, label); res[label] = r
        print(f"  {label:28} wealth={r['wealth']:9.2f} DD={r['maxdd_pct']:4.1f}% exec={r['executed']:4} "
              f"WR={r['wr']:5.1f} maxLoseStreak={r['max_lose_streak']} months={r['profitable_months']} ratchet_fired={r['ratchet_fired']}")
    print("\n=== Segments (net $ on $100, no monthly sweep) ===")
    for name, wins_ in [("OOS23", ["OOS23"]), ("OOS24", ["OOS24"]), ("NOV26", ["NOV26"])]:
        seg = prep(pd.concat([L67.segment_book(w) for w in wins_], ignore_index=True))
        line = [name]
        for label, ur, uk in [("BASE", False, False), ("A", True, False), ("B", False, True), ("C", True, True)]:
            r = simulate(seg, ur, uk, label)
            line.append(f"{label}: net={r['wealth']-100:+7.2f} WR={r['wr']:.0f} n={r['executed']}")
        print("  " + " | ".join(line))
    print("\n=== The two audit weeks inside NOV26 (entries 2026-11-07..21) ===")
    seg = prep(L67.segment_book("NOV26"))
    wk = seg[(seg.entry_time >= "2026-11-07") & (seg.entry_time <= "2026-11-21 23:59")]
    for label, ur, uk in [("BASE", False, False), ("A_ratchet", True, False), ("B_knife", False, True), ("C_both", True, True)]:
        r = simulate(wk, ur, uk, label)
        print(f"  {label:12} net={r['wealth']-100:+7.2f} exec={r['executed']} WR={r['wr']:.1f} ratchet_fired={r['ratchet_fired']}")
    (HERE / "results" / "v71_forensic.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
    print("\nsaved results/v71_forensic.json")


if __name__ == "__main__":
    main()
