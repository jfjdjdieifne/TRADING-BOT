#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_spot_above3r_forensics.py -- causal forensics ABOVE +3.0R on the
preserved x2_s3_fast24 book (973 trades) + the two Nov-2026 mysteries.

NO engine regeneration, NO frozen/archived folder touched. Reuses the
validated candle loader/replay of lab_spot_mfe_forensics (baseline there
reproduces the book exactly: compound $1,994.99).

ENGINE FACTS this lab is built on (strategy_v36_ict_champion.py):
  * LOCK_MODE="trail" (:638, :4831): the +3R floor NEVER sells; the ride
    ends on the trailed HTF BlueBox stop, a target rejection, the
    EMERGENCY wick cap at the ORIGINAL stop (:4496, ratcheted trades
    only), or a close-based floor family (P1 :4642: exec close <=
    -0.25R true-x while floor_only). Raised stops are deliberately NOT
    wick-defended (:4492).
  * New rules tested here are ENGINE-NATIVE: armed by a 5m CLOSE >= T,
    live from the next bar, exit on a 5m CLOSE <= floor (fill = close).
    Wick (Low) variants are printed side by side for contrast.
  * Original emergency stop untouched: if a new rule never fires, the
    original exit stands verbatim. No seat refill.
"""
from __future__ import annotations
import sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lab_spot_mfe_forensics as F

FEE = F.FEE
THR = [3.0, 3.5, 4.0, 5.0, 6.0, 8.0, 10.0]
PBB = [0.25, 0.50, 1.00, 1.50, 2.00, 3.00, 4.00]


# ------------------------------------------------------------- close replay
def replay_close(tr, bars, stages):
    """Arm by 5m close >= trigger (next bar live); exit at first later
    5m CLOSE <= armed floor price. Returns (R, unit, exit_time, fired)."""
    if bars is None or len(bars["h"]) == 0:
        return float(tr.R), float(tr.unit), tr.exit_time, False
    close = bars["c"]; cR = bars["cR"]; n = len(close)
    pos = 0; floor_px = None
    for trig, fl in stages:
        px = F.floor_px(bars["entry"], bars["risk"], fl)
        seg = cR[pos:]
        if not len(seg) or not (seg >= trig).any():
            break
        act = pos + int(np.argmax(seg >= trig))
        if floor_px is not None:                      # old floor guards to act
            r = _close_hit(bars, pos, act, floor_px, tr)
            if r: return r
        floor_px = px if floor_px is None else max(floor_px, px)
        pos = act + 1
    if floor_px is not None and pos < n:
        r = _close_hit(bars, pos, n - 1, floor_px, tr)
        if r: return r
    return float(tr.R), float(tr.unit), tr.exit_time, False


def _close_hit(bars, i0, i1, px, tr):
    seg = bars["c"][i0:i1 + 1]
    m = seg <= px
    if not m.any():
        return None
    j = i0 + int(np.argmax(m))
    fill = float(bars["c"][j])
    new_R = (fill * (1 - FEE) - bars["entry"] * (1 + FEE)) / bars["risk"]
    et = pd.Timestamp(bars["times"][j]).tz_localize("UTC") + pd.Timedelta(minutes=5)
    if et > tr.exit_time: et = tr.exit_time
    return float(new_R), float(new_R * bars["risk"] / bars["entry"]), et, True


_H1 = {}


def hourly_lows(sym):
    if sym not in _H1:
        ts, o, h, l, c = F.candles(sym)
        df = pd.DataFrame({"t": pd.to_datetime(ts), "l": l})
        g = df.groupby(df.t.dt.floor("h")).l.min()
        _H1[sym] = (g.index.values, g.values)
    return _H1[sym]


def replay_c5(tr, bars, K):
    """After a 5m close >= +3R: trail at the low of the last K COMPLETED
    1H candles (only raises); exit on a 5m close <= trail (fill=close)."""
    if bars is None or len(bars["h"]) == 0:
        return float(tr.R), float(tr.unit), tr.exit_time, False
    cR = bars["cR"]
    if not (cR >= 3.0).any():
        return float(tr.R), float(tr.unit), tr.exit_time, False
    act = int(np.argmax(cR >= 3.0))
    ht, hl = hourly_lows(tr.symbol)
    stop = -np.inf
    for j in range(act + 1, len(bars["c"])):
        hour = pd.Timestamp(bars["times"][j]).floor("h")
        k = np.searchsorted(ht, np.datetime64(hour))   # completed hours only
        if k >= K:
            stop = max(stop, float(hl[k - K:k].min()))
        if stop > -np.inf and bars["c"][j] <= stop:
            fill = float(bars["c"][j])
            new_R = (fill * (1 - FEE) - bars["entry"] * (1 + FEE)) / bars["risk"]
            et = pd.Timestamp(bars["times"][j]).tz_localize("UTC") + pd.Timedelta(minutes=5)
            if et > tr.exit_time: et = tr.exit_time
            return float(new_R), float(new_R * bars["risk"] / bars["entry"]), et, True
    return float(tr.R), float(tr.unit), tr.exit_time, False


def apply_close(book, bars_list, stages):
    rows = []
    for tr, b in zip(book.itertuples(), bars_list):
        rows.append(replay_close(tr, b, stages))
    d = book.copy()
    d[["new_R", "new_unit", "new_exit", "fired"]] = pd.DataFrame(rows, index=d.index)
    return d


def apply_c5(book, bars_list, K):
    rows = []
    for tr, b in zip(book.itertuples(), bars_list):
        rows.append(replay_c5(tr, b, K))
    d = book.copy()
    d[["new_R", "new_unit", "new_exit", "fired"]] = pd.DataFrame(rows, index=d.index)
    return d


def brief(d, label):
    cash = F.metrics(d, label)
    return cash


RULES = [
    ("C1a close T3.0->+0.50", [(3.0, 0.50)]),
    ("C1b close T3.0->+1.00", [(3.0, 1.00)]),
    ("C2a close T4.0->+1.00", [(4.0, 1.00)]),
    ("C2b close T4.0->+1.50", [(4.0, 1.50)]),
    ("C2c close T4.0->+2.00", [(4.0, 2.00)]),
    ("C3a close T5.0->+1.50", [(5.0, 1.50)]),
    ("C3b close T5.0->+2.00", [(5.0, 2.00)]),
    ("C3c close T5.0->+2.50", [(5.0, 2.50)]),
    ("C4  close shield 3/.3 4.5/1.5 6/3 10/6", [(3.0, 0.30), (4.5, 1.50), (6.0, 3.00), (10.0, 6.00)]),
]


if __name__ == "__main__":
    x2 = F.load_book("v58_engine", "x2_s3_fast24")
    bars_list = [F.trade_bars(t) for t in x2.itertuples()]

    print("=" * 112)
    print("TABLE 1 -- graveyard above +3R in the ORIGINAL x2 book (973)")
    print("=" * 112)
    for src, col in (("wick High", "mfe_R"), ("5m Close", "mfe_close_R")):
        print(f"-- reached by {src}:  (win R>+0.10 | BE -0.05..+0.10 | real loss R<-0.05)")
        for T in THR:
            s = x2[x2[col] >= T]
            w = (s.R > 0.10).sum(); be = ((s.R >= -0.05) & (s.R <= 0.10)).sum(); lo = (s.R < -0.05).sum()
            print(f"   MFE>={T:5.1f}R reached={len(s):4}  win={w:4}  BE={be:4}  loss={lo:4}  reasons(loss)={dict(s[s.R < -0.05].exit_reason.value_counts())}")

    print("\n-- The two Nov-2026 mysteries, bar path (close-stamped; R on closes):")
    nov = pd.read_csv(F.RES / "spot_unleashed" / "spot_base__NOV26.csv")
    for c in ("entry_time", "exit_time"):
        nov[c] = pd.to_datetime(nov[c], utc=True, format="mixed")
    for sym, day in (("BNBUSDT_5m", "2026-11-09"), ("ADAUSDT_5m", "2026-11-13")):
        t = nov[(nov.symbol == sym) & (nov.entry_time.dt.strftime("%Y-%m-%d") == day)].iloc[0]
        b = F.trade_bars(t)
        cR = b["cR"]
        first3 = int(np.argmax(cR >= 3.0)) if (cR >= 3.0).any() else -1
        peak = int(np.argmax(cR))
        print(f"\n{sym} entry {str(t.entry_time)[:16]} @ {t.entry_price} stop {t.stop_price} "
              f"-> exit {str(t.exit_time)[:16]} R={t.R:+.2f} [{t.exit_reason}] stored mfe_R={t.mfe_R} mfe_close_R={t.mfe_close_R}")
        print(f"   first 5m CLOSE >= +3R at bar #{first3} ({str(pd.Timestamp(b['times'][first3]))[:16]} closeR={cR[first3]:+.2f}); "
              f"peak close bar #{peak} closeR={cR[peak]:+.2f}; bars total={len(cR)}")
        lo_i = slice(max(0, len(cR) - 8), len(cR))
        print("   last 8 bars (closeR / lowR): " + " | ".join(
            f"{cR[i]:+.2f}/{b['lR'][i]:+.2f}" for i in range(*lo_i.indices(len(cR)))))
        after = cR[first3 + 1:] if first3 >= 0 else cR
        print(f"   min CLOSE-R after first +3R close: {after.min() if len(after) else float('nan'):+.2f}R "
              f"(a close-floor at +0.05R would have banked ~+3R-zone money; the engine's trail floor never sells)")

    print("\n" + "=" * 112)
    print("TABLE 2 -- 5m-CLOSE pullback fingerprint (min close-R for the REST of life after first close>T)")
    print("=" * 112)
    groups = {"W121": x2.R > 0, "G5_72": x2.R >= 5, "G10_35": x2.R >= 10}
    idxs = {k: [i for i, v in enumerate(m) if v] for k, m in groups.items()}
    for T in (3.0, 4.0, 5.0, 6.0, 8.0, 10.0):
        line = f"T=+{T:4.1f}R: "
        for gname, ii in idxs.items():
            reached = 0; cnt = [0] * len(PBB)
            for i in ii:
                b = bars_list[i]
                if b is None or not len(b["h"]): continue
                if not (b["cR"] >= T).any(): continue
                a = int(np.argmax(b["cR"] >= T)); reached += 1
                mn = float(b["cR"][a + 1:].min()) if a + 1 < len(b["cR"]) else T
                for k, p in enumerate(PBB):
                    if mn < p: cnt[k] += 1
            line += f"| {gname} reached={reached:3} below " + "/".join(str(v) for v in cnt) + " "
        print(line + f"   (thresholds {PBB})")

    print("\n" + "=" * 112)
    print("TABLE 3 -- engine-native 5m-CLOSE ratchet above +3R vs wick(Low) twin (973) [emergency stop untouched]")
    print("=" * 112)
    base = x2.copy(); base["new_R"] = base.R; base["new_unit"] = base.unit
    base["new_exit"] = base.exit_time; base["fired"] = False
    brief(base, "ORIGINAL x2 book")
    for name, stages in RULES:
        brief(apply_close(x2, bars_list, stages), name)
        brief(F.apply_rule(x2, bars_list, stages, "close", 0), name.replace("close", "WICK"))
    for K in (2, 3):
        brief(apply_c5(x2, bars_list, K), f"C5{K} close 1H-struct trail K={K} after +3R")
    # sensitivity: floor may only fire on bars STRICTLY BEFORE the original
    # exit bar (removes any same-bar ordering optimism vs EMERGENCY/P1)
    print("-- sensitivity (exit bar excluded):")
    for name, stages in (("C1a", [(3.0, 0.50)]), ("C1b", [(3.0, 1.00)]), ("C2a", [(4.0, 1.00)])):
        rows = []
        for tr, b in zip(x2.itertuples(), bars_list):
            bb = None
            if b is not None and len(b["h"]):
                bb = {k: (v[:max(len(b["h"]) - 1, 0)] if hasattr(v, "__len__") else v) for k, v in b.items()}
            rows.append(replay_close(tr, bb, stages))
        d = x2.copy(); d[["new_R", "new_unit", "new_exit", "fired"]] = pd.DataFrame(rows, index=d.index)
        brief(d, f"{name} STRICT")

    print("\n" + "=" * 112)
    print("TABLE 4 -- where the money actually dies: flat $ by exit reason + STOP_BLUE anatomy")
    print("=" * 112)
    x2["flat"] = 100 / 1.001 * x2.unit
    for reason, g in x2.groupby("exit_reason"):
        print(f"{reason:20} n={len(g):4} flat=${g.flat.sum():+9.2f}  avgR={g.R.mean():+6.2f}  winners(R>0)={(g.R > 0).sum()}")
    print(f"{'ALL WINNERS R>0':20} n={(x2.R > 0).sum():4} flat=${x2.loc[x2.R > 0, 'flat'].sum():+9.2f}")
    sb = x2[x2.exit_reason == "STOP_BLUE"]
    gold = x2[x2.R >= 5]
    print(f"\nSTOP_BLUE n={len(sb)}: never reached +0.5R (wick): {(sb.mfe_R < 0.5).sum()} "
          f"| reached +0.5R wick: {(sb.mfe_R >= 0.5).sum()} | reached +2R wick: {(sb.mfe_R >= 2).sum()}")
    def prof(name, d):
        sess = pd.cut(d.entry_time.dt.hour, [-1, 7, 13, 20, 24], labels=["Asia00-07", "London08-13", "NY14-20", "Late21-24"])
        # bars to first 5m close >= +0.5R (candle-derived)
        tb = []
        for i in d.index:
            b = bars_list[list(x2.index).index(i)] if False else None
        print(f"{name}: n={len(d)} symbols={dict(d.symbol.value_counts())}")
        print(f"   weekday top={dict(d.entry_time.dt.day_name().value_counts().head(3))} session={dict(sess.value_counts())}")
        print(f"   disp_mid={d.disp_mid.mean()*100:.0f}% disp_bos={d.disp_bos.mean()*100:.0f}% neither={(~d.disp_mid & ~d.disp_bos).mean()*100:.0f}% "
              f"| median risk%={d.risk_pct.median():.3f} median bars_held={d.bars_held.median():.0f} shield@entry={d.shield.mean()*100:.0f}% tier3={d.tier3_at_entry.mean()*100:.0f}%")
    prof("STOP_BLUE(412)", sb)
    prof("GOLDEN R>=5 (72)", gold)
    # candle-derived speed to +0.5R close
    pos = {id_: i for i, id_ in enumerate(x2.index)}
    def speed(d):
        vals = []
        for idx in d.index:
            b = bars_list[pos[idx]]
            if b is None or not (b["cR"] >= 0.5).any(): vals.append(np.nan)
            else: vals.append(int(np.argmax(b["cR"] >= 0.5)))
        s = pd.Series(vals)
        return f"bars-to-+0.5Rclose: reached={s.notna().sum()}/{len(s)} median={s.median()} within12bars={(s <= 12).sum()}"
    print("STOP_BLUE speed:", speed(sb))
    print("GOLDEN    speed:", speed(gold))
