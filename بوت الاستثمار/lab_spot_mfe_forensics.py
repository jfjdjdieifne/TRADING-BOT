#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_spot_mfe_forensics.py -- causal 5m candle-path forensics for the
+1.5R..+3.0R zone on champion x2_s3fast24 (973 preserved trades) + Nov26.

NO engine regeneration, NO archived/frozen folder touched. Reads the
preserved books + raw 5m OHLC and replays, bar by bar, ONLY a new
pre-+3R protective floor; every other original outcome is kept verbatim.

CAUSALITY CONTRACT (same discipline as the engine):
  * entry_time/exit_time are bar-CLOSE stamps; replay bars are those
    OPENING at/after entry_time and at/before exit_time-5m (the exit bar).
  * a floor armed by bar i (High touch or 5m Close) is live from bar i+1;
    the arming bar can never be judged against its own floor.
  * a live floor is a resting stop: on a later bar, Low <= floor exits at
    the floor (or at Open if the bar gapped below it).
  * the original +3R lock and every other exit stay 100% untouched: if
    the new floor never fires, the original exit price/time/R stand.
  * NO seat refill: a trade cut early does NOT spawn replacement trades
    (that would need engine regeneration -- forbidden here).
Accounting: spot fee 0.1%/side; floor-exit R computed net exactly as the
engine (px=(entry*(1+FEE)+F*risk)/(1-FEE)); slippage variants 0 / 2 bps
applied to the floor-exit price only. unit = net_pnl/notional = R*risk%.
"""
from __future__ import annotations
import sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
RES = HERE / "results"
DATA = HERE / "data" / "binance_5m"
FEE = 0.001
WINS = ["OLD7", "W1", "W2", "MOD_Y1", "MOD_Y2"]
TS = [1.5, 1.8, 2.0, 2.2, 2.5]
PB = [0.00, 0.25, 0.40, 0.50, 0.75, 1.00]


# ------------------------------------------------------------------ data
def load_book(sub, arm):
    fs = []
    for w in WINS:
        d = pd.read_csv(RES / sub / f"{arm}__{w}__0.csv"); d["win"] = w; fs.append(d)
    d = pd.concat(fs, ignore_index=True)
    for c in ("entry_time", "exit_time"):
        d[c] = pd.to_datetime(d[c], utc=True, format="mixed")
    d["unit"] = d.net_pnl / d.notional
    return d.sort_values("entry_time").reset_index(drop=True)


_CAND = {}


def candles(sym):
    if sym not in _CAND:
        fs = sorted((DATA / sym).glob("*.csv.gz"))
        df = pd.concat([pd.read_csv(f, parse_dates=["Datetime"]) for f in fs],
                       ignore_index=True).sort_values("Datetime")
        _CAND[sym] = (df.Datetime.values, df.Open.values, df.High.values,
                      df.Low.values, df.Close.values)
    return _CAND[sym]


def trade_bars(t):
    """Bars opening in [entry_time, exit_time-5m] as R-unit numpy arrays."""
    ts, o, h, l, c = candles(t.symbol)
    t0 = np.datetime64(t.entry_time); t1 = np.datetime64(t.exit_time) - np.timedelta64(5, "m")
    i0 = np.searchsorted(ts, t0); i1 = np.searchsorted(ts, t1, side="right")
    risk = float(t.entry_price) - float(t.stop_price)
    e = float(t.entry_price)
    sl = slice(i0, i1)
    return dict(o=o[sl], h=h[sl], l=l[sl], c=c[sl], times=ts[sl],
                risk=risk, entry=e,
                hR=(h[sl] - e) / risk, lR=(l[sl] - e) / risk,
                cR=(c[sl] - e) / risk)


def floor_px(entry, risk, F):
    return (entry * (1 + FEE) + F * risk) / (1 - FEE)


# ---------------------------------------------------------------- replay
def replay_one(tr, bars, stages, mode, slip_bps):
    """stages=[(trigger_R, floor_R)...] ascending. Returns (new_R, new_unit,
    new_exit_time, fired) -- original outcome if the floor never fires."""
    if bars is None or len(bars["h"]) == 0:
        return float(tr.R), float(tr.unit), tr.exit_time, False
    trig_src = bars["hR"] if mode == "high" else bars["cR"]
    low = bars["l"]; opn = bars["o"]
    pos = 0                      # first bar index not yet judged
    cur_floor_px = None
    n = len(low)
    for trig, fl in stages:
        px = floor_px(bars["entry"], bars["risk"], fl)
        # activation: first bar at/after pos reaching the trigger
        seg = trig_src[pos:]
        hit_act = np.argmax(seg >= trig) if len(seg) and (seg >= trig).any() else -1
        if hit_act < 0:
            break
        act = pos + int(hit_act)
        # before upgrading, the PREVIOUS floor (if any) guards bars up to act
        if cur_floor_px is not None:
            r = _floor_hit(bars, pos, act, cur_floor_px, slip_bps, tr)
            if r: return r
        cur_floor_px = px if cur_floor_px is None else max(cur_floor_px, px)
        pos = act + 1              # floor live from next bar
        if pos >= n:
            break
    if cur_floor_px is not None and pos < n:
        r = _floor_hit(bars, pos, n - 1, cur_floor_px, slip_bps, tr)
        if r: return r
    return float(tr.R), float(tr.unit), tr.exit_time, False


def _floor_hit(bars, i0, i1, px, slip_bps, tr):
    low = bars["l"][i0:i1 + 1]
    m = low <= px
    if not m.any():
        return None
    j = i0 + int(np.argmax(m))
    fill = px if bars["o"][j] >= px else bars["o"][j]     # gap-through fills at open
    fill *= (1 - slip_bps / 10000.0)
    net_per_unit = fill * (1 - FEE) - bars["entry"] * (1 + FEE)
    new_R = net_per_unit / bars["risk"]
    new_unit = new_R * bars["risk"] / bars["entry"]
    et = pd.Timestamp(bars["times"][j]).tz_localize("UTC") + pd.Timedelta(minutes=5)  # close stamp
    if et > tr.exit_time: et = tr.exit_time
    return float(new_R), float(new_unit), et, True


def apply_rule(book, bars_list, stages, mode, slip_bps):
    rows = []
    for tr, bars in zip(book.itertuples(), bars_list):
        R, u, et, fired = replay_one(tr, bars, stages, mode, slip_bps)
        rows.append((R, u, et, fired))
    d = book.copy()
    d[["new_R", "new_unit", "new_exit", "fired"]] = pd.DataFrame(rows, index=d.index)
    return d


def metrics(d, label):
    d = d.sort_values("entry_time").reset_index(drop=True)
    cash = 100.0; peak = 100.0; dd = 0.0; pnls = []
    for t in d.itertuples():
        p = cash / 1.001 * t.new_unit; pnls.append(p); cash += p
        peak = max(peak, cash); dd = max(dd, (peak - cash) / peak)
    d["pnl_c"] = pnls
    flat = (100 / 1.001 * d.new_unit).sum()
    ex = d.sort_values("new_exit")
    gp = ex.loc[ex.pnl_c > 0, "pnl_c"].sum(); gl = -ex.loc[ex.pnl_c < 0, "pnl_c"].sum()
    pf = gp / gl if gl > 0 else float("inf")
    streak = mx = 0
    for p in ex.pnl_c:
        streak = streak + 1 if p < 0 else 0; mx = max(mx, streak)
    mon = ex.groupby(ex.new_exit.dt.strftime("%Y-%m")).pnl_c.sum()
    wins = {}
    for w in ("OLD7", "MOD_Y2"):
        g = d[d.win == w]; c = 100.0
        for t in g.sort_values("entry_time").itertuples(): c += c / 1.001 * t.new_unit
        wins[w] = c
    conv = d[(d.unit <= 0) & (d.new_unit > 0)]
    conv_rec = (100 / 1.001 * conv.new_unit).sum()
    clip = d[(d.unit > 0) & d.fired & (d.new_R < d.R)]
    clip_lost = (100 / 1.001 * (clip.unit - clip.new_unit)).sum()
    monsters_clip = int(((clip.R >= 5)).sum())
    print(f"{label:34} flat=${flat:+8.2f} comp=${cash:9.2f} WR={(d.new_unit > 0).mean()*100:5.1f}% "
          f"PF={pf:5.2f} DD={dd*100:5.1f}% streak={mx:3} mo+={(mon > 0).sum()}/{len(mon)} "
          f"OLD7=${wins['OLD7']:7.2f} MOD_Y2=${wins['MOD_Y2']:7.2f} | conv {len(conv)} (+${conv_rec:6.2f} flat) "
          f"clip {len(clip)} (lost ${clip_lost:6.2f} flat, monsters {monsters_clip})")
    return cash


RULES = [
    ("F0_fix_be  T1.5->+0.05", [(1.5, 0.05)]),
    ("F1a        T1.8->+0.25", [(1.8, 0.25)]),
    ("F1b        T1.8->+0.40", [(1.8, 0.40)]),
    ("F2         T2.0->+0.05", [(2.0, 0.05)]),
    ("F2         T2.0->+0.25", [(2.0, 0.25)]),
    ("F2         T2.0->+0.40", [(2.0, 0.40)]),
    ("F2         T2.0->+0.50", [(2.0, 0.50)]),
    ("F2         T2.0->+0.75", [(2.0, 0.75)]),
    ("F2         T2.0->+1.00", [(2.0, 1.00)]),
    ("F3         T2.5->+0.50", [(2.5, 0.50)]),
    ("F3         T2.5->+0.75", [(2.5, 0.75)]),
    ("F3         T2.5->+1.00", [(2.5, 1.00)]),
    ("F3         T2.5->+1.25", [(2.5, 1.25)]),
    ("F_step 1.5/.05 2.0/.40 2.5/.80", [(1.5, 0.05), (2.0, 0.40), (2.5, 0.80)]),
]


if __name__ == "__main__":
    x2 = load_book("v58_engine", "x2_s3_fast24")
    m5 = load_book("v52_engine", "m5_kz")
    print(f"books: x2 n={len(x2)}  m5_kz n={len(m5)}")

    print("\n" + "=" * 110)
    print("TABLE 1 -- the 169: MFE>=+2.0R (wick) yet closed a REAL loss (R<-0.05)")
    print("=" * 110)
    dead = x2[(x2.mfe_R >= 2.0) & (x2.R < -0.05)]
    be2 = x2[(x2.mfe_R >= 2.0) & (x2.R >= -0.05) & (x2.R <= 0)]
    print(f"x2: reached MFE>=2.0R: {(x2.mfe_R >= 2.0).sum()} | closed <=0R: {len(dead) + len(be2)} "
          f"= BE-class {len(be2)} (R in [-0.05,0]) + REAL losses {len(dead)} (R<-0.05)  <-- the 169")
    print(f"  exit reasons of the 169: {dict(dead.exit_reason.value_counts())}")
    print(f"  ...of which wick-only (mfe_close_R<2.0, never a 5m CLOSE at +2R): {(dead.mfe_close_R < 2.0).sum()}"
          f" | with a 5m close >=2R: {(dead.mfe_close_R >= 2.0).sum()}")
    print(f"  shield never armed (be_source empty): {dead.be_source.isna().sum()} | armed: {dead.be_source.notna().sum()}"
          f" | disp_mid {int(dead.disp_mid.sum())} disp_bos {int(dead.disp_bos.sum())} | tier3_at_entry {int(dead.tier3_at_entry.sum())}")
    dm5 = m5[(m5.mfe_R >= 2.0) & (m5.R < -0.05)]
    print(f"  m5_kz comparison: same anatomy = {len(dm5)} trades, reasons {dict(dm5.exit_reason.value_counts())}")

    print("\n" + "=" * 110)
    print("TABLE 2 -- pullback fingerprint of the 121 winners (min Low-R after T, before +3R)")
    print("=" * 110)
    # precompute bars once for x2 (reused by Table 3)
    bars_list = [trade_bars(t) for t in x2.itertuples()]
    win_idx = [i for i, t in enumerate(x2.itertuples()) if t.R > 0]
    gold_idx = [i for i in win_idx if x2.R.iloc[i] >= 5]
    print(f"winners R>0: {len(win_idx)} | golden R>=5: {len(gold_idx)} | R>=10: {(x2.R >= 10).sum()}")
    for mode in ("high", "close"):
        src = "hR" if mode == "high" else "cR"
        print(f"-- activation by {'High wick' if mode == 'high' else '5m Close'}:")
        print(f"   {'T':>5} {'reachedW':>8} {'reachedG':>8} | winners falling below: "
              + " ".join(f"<{p:+.2f}" for p in PB))
        for T in TS:
            cntW = [0] * len(PB); cntG = [0] * len(PB); rW = rG = 0
            for idxs, cnts, is_gold in ((win_idx, cntW, False), (gold_idx, cntG, True)):
                rr = 0
                for i in idxs:
                    b = bars_list[i]
                    if b is None or len(b["h"]) == 0: continue
                    s = b[src]
                    if not (s >= T).any(): continue
                    a = int(np.argmax(s >= T)); rr += 1
                    # bars after activation until first +3R touch (high) or end
                    seg_end = len(b["h"])
                    h3 = np.where(b["hR"] >= 3.0)[0]
                    h3 = h3[h3 > a]
                    if len(h3): seg_end = int(h3[0])
                    if seg_end <= a + 1: mn = T
                    else: mn = float(b["lR"][a + 1:seg_end].min())
                    for k, p in enumerate(PB):
                        if mn < p: cnts[k] += 1
                if is_gold: rG = rr
                else: rW = rr
            print(f"   {T:5.1f} {rW:8} {rG:8} | W: " + " ".join(f"{v:5}" for v in cntW)
                  + " | G: " + " ".join(f"{v:5}" for v in cntG))

    print("\n" + "=" * 110)
    print("TABLE 3 -- TRUE 5m candle-path replay of pre-+3R floors on x2 (973) [original +3R lock untouched]")
    print("=" * 110)
    base = x2.copy(); base["new_R"] = base.R; base["new_unit"] = base.unit
    base["new_exit"] = base.exit_time; base["fired"] = False
    print("-- baseline (replay identity check):")
    metrics(base, "ORIGINAL x2 book")
    best = (None, -1e18)
    for mode in ("high", "close"):
        for slip in (0, 2):
            for name, stages in RULES:
                d = apply_rule(x2, bars_list, stages, mode, slip)
                tag = f"[{mode} {slip}bps] {name}"
                c = metrics(d, tag)
                if slip == 0 and c > best[1]: best = ((name, mode, stages), c)
    print(f"\nBEST by compound (0bps): {best[0][0]} [{best[0][1]}] -> ${best[1]:.2f}")

    print("\n" + "=" * 110)
    print("TABLE 4 -- Nov 2026: the 14 x2 trades, candle MFE + outcome under BEST stepped rule")
    print("=" * 110)
    nov = pd.read_csv(RES / "spot_unleashed" / "spot_base__NOV26.csv")
    for c in ("entry_time", "exit_time"):
        nov[c] = pd.to_datetime(nov[c], utc=True, format="mixed")
    nov["unit"] = nov.net_pnl / nov.notional
    name, mode, stages = best[0]
    print(f"rule: {name} [{mode} activation, 0bps]")
    nb = []
    for t in nov.itertuples():
        # candle MFE incl. entry bar (engine's own sampling frame)
        ts, o, h, l, c = candles(t.symbol)
        i0 = np.searchsorted(ts, np.datetime64(t.entry_time) - np.timedelta64(5, "m"))
        i1 = np.searchsorted(ts, np.datetime64(t.exit_time) - np.timedelta64(5, "m"), side="right")
        risk = float(t.entry_price) - float(t.stop_price)
        mfe_w = (h[i0:i1].max() - t.entry_price) / risk if i1 > i0 else 0.0
        mfe_c = (c[i0:i1].max() - t.entry_price) / risk if i1 > i0 else 0.0
        b = trade_bars(t); nb.append(b)
        R, u, et, fired = replay_one(t, b, stages, mode, 0)
        print(f"{str(t.entry_time)[:16]} {t.symbol:11} MFEwick={mfe_w:+5.2f}R MFEclose={mfe_c:+5.2f}R "
              f"orig R={t.R:+6.2f} ${t.net_pnl:+6.2f} [{t.exit_reason:18}] -> rule R={R:+6.2f} "
              f"${100/1.001*u:+6.2f} {'FIRED' if fired else 'same'}")
    dn = apply_rule(nov, nb, stages, mode, 0)
    print(f"Nov26 under rule: flat=${(100/1.001*dn.new_unit).sum():+.2f} (orig ${(100/1.001*nov.unit).sum():+.2f}) "
          f"trades fired: {int(dn.fired.sum())}/14")
