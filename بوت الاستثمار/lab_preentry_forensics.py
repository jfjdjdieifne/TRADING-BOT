#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_preentry_forensics.py -- causal PRE-entry features from raw 5m data
that the champion book never measured: daily/weekly context, PDH/PDL
liquidity geometry, 1H RSI/EMA (non-ICT merge), 24h chase, volatility
state, 15m BOS displacement body + unfilled FVG. Everything is computed
from bars strictly BEFORE the entry bar. Split-half validated outside."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lab_v67_shredder as L67

DATA = HERE / "data" / "binance_5m"


def load_sym(sym):
    frames = []
    for p in sorted((DATA / f"{sym}_5m").glob("*.csv.gz")):
        d = pd.read_csv(p, usecols=["Datetime", "Open", "High", "Low", "Close"])
        frames.append(d)
    d = pd.concat(frames, ignore_index=True)
    d["t"] = pd.to_datetime(d.Datetime, utc=True)
    return d.sort_values("t").reset_index(drop=True)


def resample(d, rule):
    g = d.set_index("t").resample(rule)
    return pd.DataFrame({"o": g.Open.first(), "h": g.High.max(),
                         "l": g.Low.min(), "c": g.Close.last()}).dropna().reset_index()


def swings(h, l, k=2):
    H, L = [], []
    for i in range(k, len(h) - k):
        if h[i] == max(h[i - k:i + k + 1]): H.append((i, h[i]))
        if l[i] == min(l[i - k:i + k + 1]): L.append((i, l[i]))
    return H, L


def flow_at(H, L, upto):
    h = [p for i, p in H if i <= upto]; l = [p for i, p in L if i <= upto]
    if len(h) < 2 or len(l) < 2: return "FLAT"
    if h[-1] > h[-2] and l[-1] > l[-2]: return "BULL"
    if h[-1] < h[-2] and l[-1] < l[-2]: return "BEAR"
    return "FLAT"


def main():
    book = L67.with_streak(L67.load_book(L67.RES / "v65_champion43_book.csv"))
    book["sym"] = book.symbol.str.replace("_5m", "", regex=False)
    out = []
    for sym, grp in book.groupby("sym"):
        d = load_sym(sym)
        t5 = d.t.values; o5, h5, l5, c5 = d.Open.values, d.High.values, d.Low.values, d.Close.values
        d1 = resample(d, "1D"); d1h, d1l, d1c = d1.h.values, d1.l.values, d1.c.values
        H1d, L1d = swings(d1h, d1l)
        d1t = d1.t.values
        b15 = resample(d, "15min"); h15, l15, c15, o15 = b15.h.values, b15.l.values, b15.c.values, b15.o.values
        t15 = b15.t.values
        # 1H indicators
        b60 = resample(d, "1h"); c60 = b60.c.values; t60 = b60.t.values
        ema50 = pd.Series(c60).ewm(span=50, adjust=False).mean().values
        ema200 = pd.Series(c60).ewm(span=200, adjust=False).mean().values
        delta = np.diff(c60, prepend=c60[0]); up = np.clip(delta, 0, None); dn = np.clip(-delta, 0, None)
        rsi = 100 - 100 / (1 + pd.Series(up).ewm(alpha=1 / 14, adjust=False).mean().values /
                           np.maximum(pd.Series(dn).ewm(alpha=1 / 14, adjust=False).mean().values, 1e-12))
        tr60 = np.maximum(b60.h.values - b60.l.values, 0)
        atr = pd.Series(tr60).rolling(14).mean().values
        atr_pct = pd.Series(atr).rolling(200).rank(pct=True).values
        pdh = np.concatenate([[np.nan], d1h[:-1]]); pdl = np.concatenate([[np.nan], d1l[:-1]])
        d1map = {str(t)[:10]: i for i, t in enumerate(d1t)}
        for tr in grp.itertuples():
            i = int(np.searchsorted(t5, np.datetime64(tr.entry_time)))
            if i < 6000 or i >= len(d): continue
            dsgn = 1 if tr.side == "LONG" else -1
            entry = c5[i - 1]
            # fix inverted short prices: use real last close as entry reference
            risk = abs(float(tr.entry_price) - float(tr.stop_price))
            risk_px = risk if abs(float(tr.entry_price) / entry - 1) < 0.05 else abs(1 / float(tr.entry_price) - 1 / float(tr.stop_price))
            j1 = int(np.searchsorted(t60, np.datetime64(tr.entry_time))) - 1
            j15 = int(np.searchsorted(t15, np.datetime64(tr.entry_time))) - 1
            di = d1map.get(str(tr.entry_time)[:10], None)
            f = {"idx_book": tr.Index, "R": float(tr.R), "mfe_R": float(tr.mfe_R), "side": tr.side,
                 "score": int(tr.score), "half": "H1" if tr.entry_time < pd.Timestamp("2025-01-01", tz="UTC") else "H2"}
            if di is not None and di > 25:
                fl = flow_at(H1d, L1d, di - 1)
                f["d1_flow_aligned"] = (fl == "BULL") if dsgn > 0 else (fl == "BEAR")
                hi20, lo20 = d1h[di - 20:di].max(), d1l[di - 20:di].min()
                f["daily_range_pos"] = (entry - lo20) / max(hi20 - lo20, 1e-9)
                f["prem_bad_daily"] = (f["daily_range_pos"] > 0.5) if dsgn > 0 else (f["daily_range_pos"] < 0.5)
                if di >= 1 and not np.isnan(pdh[di]):
                    f["dist_pdh_R"] = (pdh[di] - entry) / risk_px * dsgn * (1 if dsgn > 0 else -1)
                    f["dist_pdh_R"] = abs(pdh[di] - entry) / risk_px if dsgn > 0 else abs(entry - pdl[di]) / risk_px
                    f["wall_before_target_R"] = f["dist_pdh_R"]
            if j1 > 210:
                f["ema200_aligned"] = (entry > ema200[j1]) if dsgn > 0 else (entry < ema200[j1])
                f["ema_stack_aligned"] = (ema50[j1] > ema200[j1]) if dsgn > 0 else (ema50[j1] < ema200[j1])
                f["rsi1h"] = float(rsi[j1])
                f["rsi_extreme_against"] = (rsi[j1] > 70) if dsgn > 0 else (rsi[j1] < 30)
                f["atr_pct"] = float(atr_pct[j1]) if not np.isnan(atr_pct[j1]) else np.nan
            if i > 300:
                ret24 = (c5[i - 1] / c5[i - 289] - 1) * dsgn
                f["chase24_signed_pct"] = ret24 * 100          # + = already ran our way (chasing)
            if j15 > 30:
                # BOS displacement body: strongest directional 15m candle in last 6
                bodies = []
                for k in range(j15 - 5, j15 + 1):
                    rng = max(h15[k] - l15[k], 1e-9)
                    bodies.append(((c15[k] - o15[k]) * dsgn) / rng)
                f["bos_body_max"] = max(bodies)
                # unfilled directional FVG within last 12x15m and within 3R below/above entry
                fvg = 0
                for k in range(max(2, j15 - 11), j15 + 1):
                    if dsgn > 0 and l15[k] > h15[k - 2] and h15[k - 2] < entry: fvg = 1
                    if dsgn < 0 and h15[k] < l15[k - 2] and l15[k - 2] > entry: fvg = 1
                f["fvg_support"] = fvg
                # opposing 15m swing distance (first wall) in R
                if dsgn > 0:
                    wall = h15[max(0, j15 - 40):j15 + 1]
                    above = wall[wall > entry]
                    f["wall_R"] = (above.min() - entry) / risk_px if len(above) else 99.0
                else:
                    wall = l15[max(0, j15 - 40):j15 + 1]
                    below = wall[wall < entry]
                    f["wall_R"] = (entry - below.max()) / risk_px if len(below) else 99.0
            out.append(f)
        print(sym, "done", flush=True)
    df = pd.DataFrame(out)
    df.to_pickle(HERE / "results" / "preentry_features.pkl")
    df["fate"] = np.where(df.R <= -0.5, "LOSER", np.where(df.R > 0.5, "BIGWIN", "MID"))
    print("\nrows:", len(df))
    feats = ["d1_flow_aligned", "prem_bad_daily", "ema200_aligned", "ema_stack_aligned",
             "rsi_extreme_against", "fvg_support"]
    for c in feats:
        if c not in df: continue
        for nm, m in [("TRUE", df[c] == True), ("FALSE", df[c] == False)]:
            s = df[m]
            print(f"{c:22} {nm:5} n={len(s):4} loser%={(s.fate=='LOSER').mean()*100:5.1f} bigwin%={(s.fate=='BIGWIN').mean()*100:5.1f} avgR={s.R.mean():+.3f}")
    for c in ["daily_range_pos", "wall_R", "wall_before_target_R", "rsi1h", "atr_pct", "chase24_signed_pct", "bos_body_max"]:
        if c not in df: continue
        med = df[c].median()
        for nm, m in [("<=med", df[c] <= med), (">med", df[c] > med)]:
            s = df[m]
            print(f"{c:22} {nm:5}(med={med:6.2f}) n={len(s):4} loser%={(s.fate=='LOSER').mean()*100:5.1f} avgR={s.R.mean():+.3f}")


if __name__ == "__main__":
    main()
