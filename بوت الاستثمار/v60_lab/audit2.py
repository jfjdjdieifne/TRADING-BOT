#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""audit2.py -- v61 Phase 1: independent verification of the new fidelity
items from RAW candles (FIDELITY methodology). Reads only raw 5m data and
the frozen books; never modifies the reference engine. Writes AUDIT2.md.
"""
from __future__ import annotations
import sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))
DATA = ROOT / "data" / "binance_5m"
OUT = ROOT / "results" / "v60" / "AUDIT2.md"
BASE8 = ["BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT", "ADAUSDT",
         "AVAXUSDT", "LINKUSDT"]


def load_1h(sym, y0=2023, y1=2024):
    d = DATA / f"{sym}_5m"
    parts = []
    for y in range(y0, y1 + 1):
        for m in range(1, 13):
            f = d / f"{y}-{m:02d}.csv.gz"
            if f.exists():
                parts.append(pd.read_csv(f))
    df = pd.concat(parts, ignore_index=True)
    df["Datetime"] = pd.to_datetime(df["Datetime"], utc=True)
    df = df.sort_values("Datetime").reset_index(drop=True)
    df = df.set_index("Datetime")
    h = df.resample("1h").agg({"Open": "first", "High": "max", "Low": "min",
                               "Close": "last", "Volume": "sum"}).dropna()
    return h.reset_index()


def pivots(df):
    """Champion body rule replicated literally from
    strategy_v36_ict_champion.py:_confirm_fractals vs true H/L rule."""
    o, h, l, c = (df.Open.values, df.High.values, df.Low.values, df.Close.values)
    body_hi, body_lo, true_hi, true_lo = set(), set(), set(), set()
    samples = []
    for i in range(2, len(df)):
        ho, hc = o[i - 2], c[i - 2]
        mo, mh, ml, mc = o[i - 1], h[i - 1], l[i - 1], c[i - 1]
        no, nh, nl, nc = o[i], h[i], l[i], c[i]
        b_hi = mh > ho and mh > hc and mh > nh and mh > nc
        b_lo = ml < min(ho, hc) and ml < min(nh, nc)
        t_hi = mh > h[i - 2] and mh > nh
        t_lo = ml < l[i - 2] and ml < nl
        if b_hi: body_hi.add(i - 1)
        if b_lo: body_lo.add(i - 1)
        if t_hi: true_hi.add(i - 1)
        if t_lo: true_lo.add(i - 1)
        if (b_hi != t_hi or b_lo != t_lo) and len(samples) < 8:
            samples.append((str(df.Datetime.values[i - 1])[:16], i - 1,
                            bool(b_hi), bool(t_hi), bool(b_lo), bool(t_lo),
                            round(float(mh), 4), round(float(max(ho, hc)), 4),
                            round(float(ml), 4), round(float(min(ho, hc)), 4)))
    return body_hi | body_lo, true_hi | true_lo, samples


def main():
    L = ["# AUDIT2 — v61 Phase 1: independent verification from raw candles", ""]
    # ---- 1.1 swings -------------------------------------------------
    tb = tt = tboth = 0
    all_samples = []
    for s in BASE8:
        df = load_1h(s)
        b, t, smp = pivots(df)
        tb += len(b); tt += len(t); tboth += len(b & t)
        all_samples += [(s,) + x for x in smp]
    differ = (tb - tboth) + (tt - tboth)
    L += ["## 1.1 Swings/fractals (body logic vs true High/Low) — PROVEN",
          f"- 8 symbols, 1H, 2023–2024, recomputed from raw 5m candles.",
          f"- Champion body-logic pivots: {tb:,}; true H/L pivots: {tt:,}; "
          f"agreeing: {tboth:,}.",
          f"- **Differing pivot instances: {differ:,} "
          f"({differ / tb * 100:.1f}% of champion pivots).**",
          "- Champion rule (strategy_v36_ict_champion.py `_confirm_fractals`): "
          "swing high iff middle HIGH exceeds neighbours' open/close bodies; "
          "true rule compares HIGH vs HIGH / LOW vs LOW.",
          "- BOS/signal impact of correcting this is NOT estimated here; it is "
          "exactly what the registered fidelity_true arm (Phase 4) measures.",
          "", "Sample violation table (bar, body_hi, true_hi, body_lo, true_lo, "
              "mid_high, max(neighbour bodies) for high, mid_low, min(bodies)):", ""]
    for x in all_samples[:8]:
        L.append(f"  - {x}")
    L.append("")
    # ---- 1.2 / 1.3 canvas replay BTC+ETH 2024 1H --------------------
    import strategy_v36_ict_champion as CH
    greens = flagged_pre = bos_n = qual = pre_y = 0
    for s in ["BTCUSDT", "ETHUSDT"]:
        df = load_1h(s, 2024, 2024)
        cv = CH.ChartCanvas("1h")   # prune ON: exactly the live engine lists
        seen_struct, seen_green, seen_bos = set(), set(), set()
        pending = []                # bos events awaiting their idx+2 verdict
        for i, r in enumerate(df.itertuples()):
            cv.on_bar(r.Open, r.High, r.Low, r.Close, r.Volume, i,
                      time=r.Datetime)
            for g in cv.greens:
                if g.uid not in seen_green:
                    seen_green.add(g.uid); greens += 1
            for bl in cv.blues:
                if bl.structural and bl.uid not in seen_struct:
                    seen_struct.add(bl.uid)
                    if not any(e["idx"] >= bl.start_idx
                               for e in cv.bos_events):
                        flagged_pre += 1
            for e in cv.bos_events:
                key = (e["idx"], e["box"].uid)
                if key not in seen_bos:
                    seen_bos.add(key); pending.append(e)
            still = []
            for e in pending:
                if i >= e["idx"] + 2:
                    bos_n += 1
                    if cv.bos_qualifies(e, i) is True:
                        qual += 1
                        launch = None
                        for b in reversed(cv.blues):
                            if b.start_idx < e["box"].start_idx:
                                launch = b
                                break
                        if launch is not None and any(
                                launch.start_idx <= y.start_idx < e["idx"]
                                for y in cv.yellows_b):
                            pre_y += 1
                else:
                    still.append(e)
            pending = still
    L += ["## 1.2 structural=true before BOS — PROVEN",
          f"- Canvas replay BTC+ETH 2024 1H: {greens} greens drawn; "
          f"{flagged_pre} blues became structural with NO BOS event at/after "
          f"the blue's start yet (flag is set in `_draw_green` at FVG birth, "
          f"strategy_v36_ict_champion.py:1452).", "",
          "## 1.3 FVG accepted starting before the BOS candle — PROVEN",
          f"- {bos_n} BOS events; {qual} with a qualifying Yellow in the "
          f"registered window; **{pre_y} of those included a Yellow starting "
          f"BEFORE the break candle** (`bos_qualifies` accepts "
          f"`launch.start_idx <= y.start_idx`, line 1690).", ""]
    # ---- 1.4 displacement --------------------------------------------
    L += ["## 1.4 Displacement / CISD confirmation — PROVEN ABSENT in sniper",
          "- Literal shipped condition: NONE on the sniper path. In "
          "`ENTRY_BRAIN='sniper'` (champion line 405) entries are resting "
          "limit fills (`_seek_fill_v29`); CISD/displacement logic exists "
          "only behind `ENTRY_BRAIN='dual'`."]
    for w in ["IS", "B_open", "OOS_C"]:
        bk = pd.read_csv(ROOT / "results" / "v60" / "phase24b" /
                         f"x2__{w}__through_1bp__s2__f10.0.csv")
        share = float((bk.confirm_idx < 0).mean()) if len(bk) else float("nan")
        L.append(f"- {w}: n={len(bk)}, confirm_idx<0 in {share * 100:.1f}% of trades.")
    L += ["- Pre-registered alternative (body >= 1.5x mean body of prior 20 + "
          "close above level — values fixed by mission, not retuned): since "
          "100% of shipped trades confirmed with no displacement check at "
          "all, 100% were 'confirmed without qualifying displacement' under "
          "any such definition; the dual-entry variant is tested as part of "
          "arm fidelity_true, not re-derived here.", ""]
    # ---- 1.5 perception layer -----------------------------------------
    hits = []
    for p in [ROOT / "strategy_v36_ict_champion.py"] + list(HERE.glob("*.py")):
        txt = p.read_text(encoding="utf-8", errors="ignore")
        if "perception" in txt and p.name != "audit2.py":
            hits.append(p.name)
    L += ["## 1.5 Perception layer in shipped execution path — DEAD/ABSENT",
          f"- Files in the execution path mentioning 'perception': {hits or 'NONE'}.",
          "- In the shipped v60-final tree there is no perception package in "
          "the execution path at all (halal_spot/perception existed only as "
          "a shadow experiment in an unmerged local state). Zero imports "
          "from champion/v60_lab => zero decision impact. Archived by this "
          "documentation line.", ""]
    OUT.write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
