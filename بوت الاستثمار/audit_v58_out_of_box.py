#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""audit_v58_out_of_box.py -- Stage-1 forensics (saved books + 5m replay).
T1: BE trades that touched >=+2.5R (the 101 scandal) vs golden runners.
T2: STOP_BLUE+EMERGENCY (435) that outran the old P1 cap (max_r>=0.30).
T3: single-seat theft per symbol (u1_stop_streak & m5_kz), depth split.
T4: 1x spot vs 2x/3x futures preview on $100/$200/$300/$500 (m5_kz book).
"""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
RES = HERE / "results"
DATA = HERE / "data" / "binance_5m"
WINS = ["W1", "W2", "OLD7", "MOD_Y1", "MOD_Y2"]


def book(eng, arm):
    out = []
    for w in WINS:
        p = RES / eng / f"{arm}__{w}__0.csv"
        if not p.exists():
            continue
        d = pd.read_csv(p)
        d["entry_time"] = pd.to_datetime(d.entry_time, utc=True, format="mixed")
        d["exit_time"] = pd.to_datetime(d.exit_time, utc=True, format="mixed")
        d["win"] = w
        out.append(d)
    b = pd.concat(out, ignore_index=True).sort_values("entry_time")
    return b.reset_index(drop=True)


_cache = {}


def bars5(sym, t0, t1):
    """sym is the book symbol, e.g. 'SOLUSDT_5m' == data dir name."""
    months = pd.period_range(t0 - pd.Timedelta(days=2),
                             t1 + pd.Timedelta(days=2), freq="M")
    frames = []
    for m in months:
        p = DATA / sym / f"{m}.csv.gz"
        if not p.exists():
            continue
        if p not in _cache:
            d = pd.read_csv(p)
            d["open_time"] = pd.to_datetime(d["Datetime"], utc=True, format="mixed")
            _cache[p] = (d[["open_time", "Open", "High", "Low", "Close"]]
                         .rename(columns={"Open": "open", "High": "high",
                                          "Low": "low", "Close": "close"})
                         .sort_values("open_time"))
        frames.append(_cache[p])
    if not frames:
        return None
    df = pd.concat(frames, ignore_index=True)
    return df.drop_duplicates("open_time").sort_values("open_time")


def sym_of(s):
    return str(s).split("_")[0]


def replay_after_touch(tr):
    """5m replay: min_r after first +2.5R / +3.0R touch and the hypothetical
    hard-ratchet PnL (stop +1.0R after 2.5R, +1.6R after 3.0R, causal: the
    ratchet can only fire on bars AFTER the touch bar)."""
    df = bars5(str(tr.symbol), tr.entry_time, tr.exit_time)
    if df is None:
        return None
    seg = df[(df.open_time >= tr.entry_time) & (df.open_time <= tr.exit_time)]
    if len(seg) < 2:
        return None
    e, r = float(tr.entry_price), float(tr.entry_price) - float(tr.stop_price)
    if r <= 0:
        return None
    hi = (seg.high.values - e) / r
    lo = (seg.low.values - e) / r
    out = {}
    for lvl, key in ((2.5, "25"), (3.0, "30")):
        touch = np.where(hi >= lvl)[0]
        if len(touch):
            i = int(touch[0])
            out[f"min_r_after_{key}r"] = float(lo[i + 1:].min()) if i + 1 < len(lo) else float(lo[i])
            out[f"touch_{key}"] = i
        else:
            out[f"min_r_after_{key}r"] = None
            out[f"touch_{key}"] = None
    # hypothetical ratchet simulation
    stop_r, hypo_exit_r = -1.0, None
    t25 = out["touch_25"]; t30 = out["touch_30"]
    for i in range(len(seg)):
        if t25 is not None and i > t25:
            stop_r = max(stop_r, 1.0)
        if t30 is not None and i > t30:
            stop_r = max(stop_r, 1.6)
        if i > 0 and stop_r > -1.0 and lo[i] <= stop_r:
            hypo_exit_r = stop_r
            break
    if hypo_exit_r is None:  # ran to actual exit
        hypo_exit_r = float(tr.R)
    notional = float(tr.notional)
    hypo_net = hypo_exit_r * r * float(tr.qty0) - float(tr.entry_fee) - 0.0004 * notional
    out["hypo_net"] = float(hypo_net)
    return out


def table1(name, b):
    be = b[b["class"] == "BE"]
    gold = b[b["class"] == "WIN"]
    blown = be[be.mfe_R >= 2.5]
    print(f"\n### T1 [{name}] BREAKEVEN n={len(be)} | touched>=2.5R: {len(blown)}")
    for lvl in (2.5, 2.8, 3.0, 3.5, 4.0):
        print(f"  BE with mfe_R >= {lvl}: {(be.mfe_R >= lvl).sum()}")
    res = {"be_n": int(len(be)), "be_ge25": int(len(blown)),
           "levels": {str(l): int((be.mfe_R >= l).sum()) for l in (2.5, 2.8, 3.0, 3.5, 4.0)}}
    for label, grp in (("blown_BE", blown), ("golden", gold)):
        mins25, mins30, hypo_delta = [], [], []
        for tr in grp.itertuples():
            rp = replay_after_touch(tr)
            if rp is None:
                continue
            if rp["min_r_after_25r"] is not None:
                mins25.append(rp["min_r_after_25r"])
            if rp["min_r_after_30r"] is not None:
                mins30.append(rp["min_r_after_30r"])
            if label == "blown_BE":
                hypo_delta.append(rp["hypo_net"] - float(tr.net_pnl))
        res[label] = {
            "n_replayed": len(mins25),
            "min_r_after_25r_median": round(float(np.median(mins25)), 2) if mins25 else None,
            "min_r_after_25r_p10": round(float(np.percentile(mins25, 10)), 2) if mins25 else None,
            "min_r_after_30r_median": round(float(np.median(mins30)), 2) if mins30 else None,
            "frac_dipped_below_1.0_after_25r": round(float(np.mean([m < 1.0 for m in mins25])), 3) if mins25 else None,
            "frac_dipped_below_1.6_after_30r": round(float(np.mean([m < 1.6 for m in mins30])), 3) if mins30 else None,
        }
        if label == "blown_BE":
            res[label]["hypo_ratchet_extra_usd"] = round(float(np.sum(hypo_delta)), 2)
            res[label]["hypo_ratchet_n"] = len(hypo_delta)
        print(f"  {label}: {res[label]}")
    return res


def table2(m5):
    los = m5[m5.exit_reason.isin(["STOP_BLUE", "EMERGENCY_STOP"]) & (m5["class"] == "LOSS")]
    mid = los[(los.mfe_R >= 0.30) & (los.mfe_R < 0.80)]
    print(f"\n### T2 STOP_BLUE+EMERGENCY n={len(los)} | mfe in [0.30,0.80): {len(mid)}"
          f" | mfe<0.30: {(los.mfe_R < 0.30).sum()} | mfe>=0.80: {(los.mfe_R >= 0.80).sum()}")
    cand = los[los.mfe_R < 0.80]
    saved, fired = 0.0, 0
    for tr in cand.itertuples():
        df = bars5(str(tr.symbol), tr.entry_time, tr.exit_time)
        if df is None:
            continue
        seg = df[(df.open_time >= tr.entry_time) & (df.open_time <= tr.exit_time)]
        if len(seg) <= 6:
            continue  # trade already dead before bar 6: P1 could not fire
        e, r = float(tr.entry_price), float(tr.entry_price) - float(tr.stop_price)
        if r <= 0:
            continue
        c6 = float(seg.close.iloc[6])
        if c6 <= e - 0.25 * r:
            hypo = (c6 / e - 1.0) * float(tr.notional) - float(tr.entry_fee) - 0.0004 * float(tr.notional)
            saved += hypo - float(tr.net_pnl)
            fired += 1
    print(f"  P1@bar6 (mfe<0.80) would have fired on {fired}/{len(cand)} trades,"
          f" net saving vs actual: {saved:+.2f}$ (positive = saved)")
    return {"n_stop": int(len(los)), "mid_030_080": int(len(mid)),
            "lt030": int((los.mfe_R < 0.30).sum()), "ge080": int((los.mfe_R >= 0.80).sum()),
            "p1_fired": int(fired), "p1_saving_usd": round(float(saved), 2)}


def table3(name, b):
    print(f"\n### T3 seat theft [{name}]")
    b = b.copy()
    b["sym"] = b.symbol.map(sym_of)
    denom = (b.entry_line - b.stop_price)
    b["d"] = np.where(denom > 0, (b.entry_line - b.entry_price) / denom, 0.0)
    rows = {}
    for sym, g in b.groupby("sym"):
        gp, gn = g.net_pnl[g.net_pnl > 0].sum(), -g.net_pnl[g.net_pnl < 0].sum()
        sh = g[g.d < 0.35]; dp = g[g.d >= 0.35]
        rows[sym] = {"n": int(len(g)), "seat_h": round(float(g.bars_held.sum()) * 5 / 60, 1),
                     "net": round(float(g.net_pnl.sum()), 2),
                     "pf": round(float(gp / gn), 3) if gn > 0 else None,
                     "shallow_n": int(len(sh)), "shallow_net": round(float(sh.net_pnl.sum()), 2),
                     "deep_n": int(len(dp)), "deep_net": round(float(dp.net_pnl.sum()), 2)}
        print(f"  {sym:9s} n={len(g):4d} seat={rows[sym]['seat_h']:7.1f}h net={rows[sym]['net']:+8.2f}"
              f" PF={rows[sym]['pf']} | d<0.35: n={len(sh)} net={sh.net_pnl.sum():+8.2f}"
              f" | d>=0.35: n={len(dp)} net={dp.net_pnl.sum():+8.2f}")
    return rows


def lev_preview(b, label="m5_kz"):
    """Fixed-notional preview (NO compounding): every trade sized at
    notional = L * C; futures pay 0.04%/side (0.08% * L * C per trade)."""
    print(f"\n### T4 leverage preview [{label}] (fixed notional = L x capital, fee 0.04%/side futures)")
    b = b.sort_values("entry_time")
    max_stop_pct = float(((b.entry_price - b.stop_price) / b.entry_price).max() * 100)
    out = {}
    for L in (1, 2, 3):
        for C in (100.0, 200.0, 300.0, 500.0):
            pnls, months = [], []
            for tr in b.itertuples():
                pnl = L * (C / 100.0) * float(tr.net_pnl)
                if L > 1:
                    pnl -= 0.0008 * L * C
                pnls.append(pnl); months.append(str(tr.exit_time)[:7])
            pnls = np.array(pnls)
            eq = C + np.concatenate([[0.0], np.cumsum(pnls)])
            peak = np.maximum.accumulate(eq)
            maxdd = float(((peak - eq) / np.where(peak > 0, peak, 1)).max() * 100)
            streak, worst_streak = 0.0, 0.0
            for p_ in pnls:
                streak = streak + p_ if p_ < 0 else 0.0
                worst_streak = min(worst_streak, streak)
            mo = pd.Series(pnls).groupby(months).sum()
            wins, losses = pnls[pnls > 0], pnls[pnls < 0]
            out[f"{L}x_{int(C)}"] = {
                "avg_month_usd": round(float(mo.mean()), 2),
                "avg_month_pct": round(float(mo.mean() / C * 100), 2),
                "avg_win_month_usd": round(float(mo[mo > 0].mean()), 2),
                "avg_win_trade_usd": round(float(wins.mean()), 2),
                "avg_loss_trade_usd": round(float(losses.mean()), 2),
                "worst_streak_usd": round(float(worst_streak), 2),
                "worst_streak_pct": round(float(worst_streak / C * 100), 2),
                "maxdd_pct": round(maxdd, 1),
                "worst_trade_pct": round(float(pnls.min() / C * 100), 2),
                "max_stop_move_pct_xL": round(max_stop_pct * L, 2),
                "final_equity": round(float(eq[-1]), 2),
                "liquidation_risk_pct": 0.0}
            r = out[f"{L}x_{int(C)}"]
            print(f"  {L}x ${int(C):3d}: mo {r['avg_month_usd']:+7.2f}$ ({r['avg_month_pct']:+.2f}%)"
                  f" winmo {r['avg_win_month_usd']:+7.2f}$ wintr {r['avg_win_trade_usd']:+6.2f}$"
                  f" losstr {r['avg_loss_trade_usd']:+6.2f}$ streak {r['worst_streak_usd']:+7.2f}$"
                  f" ({r['worst_streak_pct']:.1f}%) MaxDD {r['maxdd_pct']}% worstTrade {r['worst_trade_pct']}%"
                  f" stopMove {r['max_stop_move_pct_xL']}% final {r['final_equity']:.2f}$ liq 0%")
    return out


def main():
    m5 = book("v52_engine", "m5_kz")
    u1 = book("v57_engine", "u1_stop_streak")
    print(f"books: m5_kz n={len(m5)} net={m5.net_pnl.sum():+.2f} | u1 n={len(u1)} net={u1.net_pnl.sum():+.2f}")
    res = {"t1_m5": table1("m5_kz", m5), "t1_u1": table1("u1_stop_streak", u1),
           "t2": table2(m5), "t3_m5": table3("m5_kz", m5), "t3_u1": table3("u1_stop_streak", u1),
           "t4_m5": lev_preview(m5)}
    (RES / "_v58_stage1.json").write_text(json.dumps(res, indent=1, default=str))
    print("\nsaved results/_v58_stage1.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
