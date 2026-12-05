#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_spot_exit_brain_forensics.py -- Regime-Gated Exit Brain for
x2_s3fast24. Stage A (book+candle scan) and Stage B (causal 5m-close
simulation). NO engine generation, NO frozen/archived folder touched.

THE BRAIN (declared rules only, no threshold grids):
  * GOLDEN path: displacement has occurred -> original engine logic
    100% (+ optional C1a arm: 5m-close >= +3R arms a +0.50R close-floor).
  * COLD path: zero displacement at the first 5m close >= +2.0R ->
    Chandelier: floor_R = max_close_R - 1.0R, exits on a 5m CLOSE <=
    floor (full 0.1%/side fees), rises with every new close peak.
  * MANDATORY PROMOTION: disp_bos (or disp_mid) appearing while the
    Chandelier is live cancels it instantly; original logic resumes.

DISPLACEMENT, recomputed causally from 5m closes (engine :4664-4693):
  * disp_mid := close > purple_mid (book-stored level). VALIDATED: the
    recomputation reproduces the book's final disp_mid flag 100%.
  * disp_bos := close > broken_red.top (book-stored red box broken at
    entry; engine entry_ceiling itself is not stored). Proxy validated
    vs the book's final disp_bos flag: 94% sensitivity (timing differs:
    5m closes here vs exec-frame closes in the engine) -- disclosed.
SIMULATION DISCIPLINE (as in a553614): new rules may fire only on bars
strictly BEFORE the original exit bar; no seat refill; if a rule never
fires the original exit stands verbatim.
"""
from __future__ import annotations
import ast
import sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lab_spot_mfe_forensics as F
import lab_spot_above3r_forensics as A3

FEE = F.FEE


def _top(s):
    try:
        return float(ast.literal_eval(s)["top"])
    except Exception:
        return np.nan


def brain_replay(tr, bars, act_T=2.0, K=1.0, c1a=False):
    """One causal pass. Returns dict with outcomes for arms A0..A3 plus
    diagnostics. bars must already exclude the original exit bar."""
    orig = (float(tr.R), float(tr.unit), tr.exit_time, False)
    if bars is None or len(bars["h"]) == 0:
        return dict(A0=orig, A1=orig, A2=orig, A3=orig, reached=False,
                    cold=False, promoted=False, milked=False, clipped_monster=False)
    close = bars["c"]; cR = bars["cR"]; n = len(close)
    mid = float(tr.purple_mid) if pd.notna(tr.purple_mid) else np.inf
    bos = float(tr.bos_top) if pd.notna(tr.bos_top) else np.inf
    disp = (close > mid) | (close > bos)
    # ---- C1a outcome (all trades / golden-only caller decides) --------
    c1a_out = A3.replay_close(tr, bars, [(3.0, 0.50)])
    # ---- brain ---------------------------------------------------------
    reached = bool((cR >= act_T).any())
    cold = False; promoted = False; milk = None
    if reached:
        act = int(np.argmax(cR >= act_T))
        cold = not bool(disp[:act + 1].any())
        if cold:
            peak = float(cR[act])
            for j in range(act + 1, n):
                if disp[j]:                       # promotion first
                    promoted = True; break
                if cR[j] <= peak - K:             # chandelier close-exit
                    fill = float(close[j])
                    new_R = (fill * (1 - FEE) - bars["entry"] * (1 + FEE)) / bars["risk"]
                    et = pd.Timestamp(bars["times"][j]).tz_localize("UTC") + pd.Timedelta(minutes=5)
                    if et > tr.exit_time: et = tr.exit_time
                    milk = (float(new_R), float(new_R * bars["risk"] / bars["entry"]), et, True)
                    break
                peak = max(peak, float(cR[j]))
    golden = reached and not cold
    brain_out = milk if milk else orig          # A2 brain only
    if c1a:  # A3: golden (incl. promoted) also gets C1a; milked stays milked
        a3_out = milk if milk else (c1a_out if (golden or promoted or not reached) else orig)
        # cold trades that never milked and never promoted: if C1a arms on
        # a still-cold trade it would violate the regime split -> original
        if cold and not milk and not promoted:
            a3_out = orig
    else:
        a3_out = brain_out
    a1_out = c1a_out                            # A1: C1a for everyone
    clipped = bool(milk and tr.R >= 5 and milk[0] < tr.R)
    return dict(A0=orig, A1=a1_out, A2=brain_out, A3=a3_out, reached=reached,
                cold=cold, promoted=promoted, milked=bool(milk),
                clipped_monster=clipped)


def apply_brain(book, bars_list, act_T=2.0, K=1.0):
    res = [brain_replay(t, b, act_T, K, c1a=True) for t, b in zip(book.itertuples(), bars_list)]
    out = {}
    for arm in ("A0", "A1", "A2", "A3"):
        d = book.copy()
        d[["new_R", "new_unit", "new_exit", "fired"]] = pd.DataFrame(
            [r[arm] for r in res], index=d.index)
        # fired flag for A2/A3 must mean "brain or C1a changed the exit"
        d["changed"] = [r[arm][3] for r in res]
        out[arm] = d
    diag = pd.DataFrame([{k: r[k] for k in ("reached", "cold", "promoted", "milked", "clipped_monster")} for r in res], index=book.index)
    return out, diag


def monthly_red(d, label):
    d = d.sort_values("entry_time").reset_index(drop=True)
    cash = 100.0; pnls = []
    for t in d.itertuples():
        p = cash / 1.001 * t.new_unit; pnls.append(p); cash += p
    d["pnl_c"] = pnls
    ex = d.sort_values("new_exit")
    mon = ex.groupby(ex.new_exit.dt.strftime("%Y-%m")).pnl_c.sum()
    red = mon[mon < 0]
    print(f"{label}: green={int((mon > 0).sum())} red={len(red)} worst={red.min() if len(red) else 0:+.2f} ({red.idxmin() if len(red) else '-'})")
    return mon


if __name__ == "__main__":
    x2 = F.load_book("v58_engine", "x2_s3_fast24")
    raw = pd.concat([pd.read_csv(F.RES / "v58_engine" / f"x2_s3_fast24__{w}__0.csv") for w in F.WINS], ignore_index=True)
    raw["key"] = raw.entry_time.astype(str) + raw.symbol + raw.entry_price.astype(str)
    lut = raw.set_index("key")
    key = x2.entry_time.astype(str) + x2.symbol + x2.entry_price.astype(str)
    x2["purple_mid"] = key.map(lut.purple_mid).values
    x2["bos_top"] = key.map(lut.broken_red.map(_top)).values
    assert x2.purple_mid.notna().all()
    # bars strictly BEFORE the original exit bar (drop last bar)
    bars_list = []
    for t in x2.itertuples():
        b = F.trade_bars(t)
        if b is not None and len(b["h"]):
            b = {k: (v[:max(len(b["h"]) - 1, 0)] if hasattr(v, "__len__") and not isinstance(v, float) else v) for k, v in b.items()}
        bars_list.append(b)

    print("=" * 112); print("STAGE A1/A2 -- fate at first 5m close >= +2.0R (displacement recomputed from candles)"); print("=" * 112)
    arms, diag = apply_brain(x2, bars_list)
    x2d = pd.concat([x2, diag], axis=1)
    cats = [("monsters R>=10", x2d.R >= 10), ("monsters R>=5", x2d.R >= 5),
            ("ordinary winners 0.10<R<5", (x2d.R > 0.10) & (x2d.R < 5)),
            ("BE-dead -0.05..+0.10", (x2d.R >= -0.05) & (x2d.R <= 0.10)),
            ("loss-dead R<-0.05", x2d.R < -0.05)]
    print(f"reached +2.0R close: {int(x2d.reached.sum())}/973 | cold at activation: {int((x2d.reached & x2d.cold).sum())} | golden: {int((x2d.reached & ~x2d.cold).sum())}")
    for name, m in cats:
        s = x2d[m & x2d.reached]
        print(f"  {name:28} reached={len(s):4}  GOLDEN={int((~s.cold).sum()):4}  COLD={int(s.cold.sum()):4}")
    cold_mon5 = int(((x2d.R >= 5) & x2d.reached & x2d.cold).sum())
    cold_mon10 = int(((x2d.R >= 10) & x2d.reached & x2d.cold).sum())
    print(f"\n*** FATEFUL NUMBER: cold monsters at +2R activation: R>=5: {cold_mon5} | R>=10: {cold_mon10} ***")

    print("\n" + "=" * 112); print("STAGE A3/A4 -- the cold pool and the Chandelier harvest estimate (K=1.0)"); print("=" * 112)
    pool = x2d[x2d.reached & x2d.cold].copy()
    pool["flat"] = 100 / 1.001 * pool.unit
    a2 = arms["A2"]; pool["flat_new"] = (100 / 1.001 * a2.new_unit[pool.index])
    print(f"cold pool n={len(pool)} | original flat=${pool.flat.sum():+.2f} | mean close-MFE={pool.mfe_close_R.mean():.2f}R | median={pool.mfe_close_R.median():.2f}R")
    print(f"milked={int(pool.milked.sum())} promoted={int(pool.promoted.sum())} untouched={int((~pool.milked & ~pool.promoted).sum())}")
    print(f"harvest: brain flat=${pool.flat_new.sum():+.2f} vs original ${pool.flat.sum():+.2f} -> delta ${pool.flat_new.sum() - pool.flat.sum():+.2f} (flat $100/trade)")

    print("\n" + "=" * 112); print("STAGE A6 -- sensitivity only (NOT candidates): activation/K variants, brain-only"); print("=" * 112)
    for act_T, K in ((1.8, 1.0), (2.0, 0.75), (2.0, 1.25)):
        a, dg = apply_brain(x2, bars_list, act_T, K)
        p = dg.reached & dg.cold
        delta = (100 / 1.001 * (a["A2"].new_unit[p] - x2.unit[p])).sum()
        print(f"  act=+{act_T}R K={K}: cold={int(p.sum())} milked={int(dg.milked.sum())} promoted={int(dg.promoted.sum())} "
              f"cold-pool delta=${delta:+.2f} clipped monsters={int(dg.clipped_monster.sum())}")

    print("\n" + "=" * 112); print("STAGE B -- causal 5m-close simulation, arms A0|A1|A2|A3 (no exit bar, no seat refill)"); print("=" * 112)
    mons = {}
    for arm in ("A0", "A1", "A2", "A3"):
        F.metrics(arms[arm], arm + (" original" if arm == "A0" else ""))
        mons[arm] = arms[arm].loc[x2.R >= 5, "new_R"].sum()
    print(f"monster R-sum preserved (orig {x2.loc[x2.R >= 5, 'R'].sum():.1f}R over 72): " +
          " | ".join(f"{a}={mons[a]:.1f}R" for a in mons))
    print(f"cold milked={int(diag.milked.sum())} (captured flat ${pool.flat_new[pool.milked].sum():+.2f} vs orig ${pool.flat[pool.milked].sum():+.2f}) | "
          f"promotions={int(diag.promoted.sum())} -> their final flat under A3=${(100 / 1.001 * arms['A3'].new_unit[diag.promoted]).sum():+.2f} (orig ${(100 / 1.001 * x2.unit[diag.promoted]).sum():+.2f})")
    print(f"clipped monsters (kill criterion 1): A2/A3 = {int(diag.clipped_monster.sum())}")

    print("\n-- months (compound path) original vs A3:")
    mon0 = monthly_red(arms["A0"], "A0 original")
    mon3 = monthly_red(arms["A3"], "A3 brain+C1a")
    red0 = set(mon0[mon0 < 0].index)
    turned = [m for m in red0 if mon3.get(m, 0) >= 0]
    print(f"red months original={len(red0)} | turned >=0 under A3: {len(turned)} {turned}")

    print("\n-- Nov 2026 under the brain (14 trades, A3 logic):")
    nov = pd.read_csv(F.RES / "spot_unleashed" / "spot_base__NOV26.csv")
    for c in ("entry_time", "exit_time"):
        nov[c] = pd.to_datetime(nov[c], utc=True, format="mixed")
    nov["unit"] = nov.net_pnl / nov.notional
    nov["bos_top"] = nov.broken_red.map(_top).values
    nb = []
    for t in nov.itertuples():
        b = F.trade_bars(t)
        if b is not None and len(b["h"]):
            b = {k: (v[:max(len(b["h"]) - 1, 0)] if hasattr(v, "__len__") and not isinstance(v, float) else v) for k, v in b.items()}
        nb.append(b)
    nres = [brain_replay(t, b, 2.0, 1.0, c1a=True) for t, b in zip(nov.itertuples(), nb)]
    for arm in ("A0", "A2", "A3"):
        tot = sum(100 / 1.001 * r[arm][1] for r in nres)
        print(f"  Nov26 {arm}: flat=${tot:+.2f}")
    print(f"  Nov26 cold reached: {sum(r['cold'] for r in nres)} milked: {sum(r['milked'] for r in nres)} promoted: {sum(r['promoted'] for r in nres)}")
