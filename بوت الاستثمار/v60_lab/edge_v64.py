#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""edge_v64.py -- NEW independent edge SR1 (v64), NOT champion surgery.
Frozen definition (trials.csv V64_SR1): 1H sweep of the 20-bar low with a
reclaim close, displacement confirmation on the next bar (close > sweep
bar high), entry at the following bar open. Stop = sweep low - 0.25*ATR14.
4H trend filter (last completed 4H close > 50-bar SMA). Exits: intrabar
stop (stop-first), 10-bar low channel close -> next open, 720-bar cap.
Risk 1% of equity, notional capped at cash (spot, no leverage).
Fees 10bp/side, slippage 2bp on market entries/exits. Fully causal.
Usage: python3 edge_v64.py <IS|B_open|OOS_C> [tag]
Writes results/v64/<tag>__<window>_trades.csv and prints basket metrics.
"""
from __future__ import annotations
import sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA5 = ROOT / "data" / "binance_5m"
PARQUET = ROOT / "data" / "binance_5m_v60"
OUT = ROOT / "results" / "v64"
BASE8 = ["BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT", "ADAUSDT",
         "AVAXUSDT", "LINKUSDT"]
WINDOWS = {"IS": ("2023-01-01", "2024-12-31"), "B_open": ("2019-01-01", "2021-12-31"),
           "OOS_C": ("2023-01-01", "2026-11-30")}
YEARS = {"IS": 2.0, "B_open": 3.0, "OOS_C": 47 / 12}
FEE, SLIP = 0.0010, 0.0002


def load_5m(sym, window):
    if window == "B_open":
        df = pd.read_parquet(PARQUET / f"{sym}_5m.parquet")
        df = df.rename(columns={"open": "Open", "high": "High", "low": "Low",
                                "close": "Close", "volume": "Volume"})
        df["Datetime"] = pd.to_datetime(df.Datetime).dt.tz_localize(None)
        return df.sort_values("Datetime").reset_index(drop=True)
    parts = []
    d = DATA5 / f"{sym}_5m"
    y0, y1 = (2019, 2021) if window == "B_open" else (2023, 2026)
    for y in range(y0, y1 + 1):
        for m in range(1, 13):
            f = d / f"{y}-{m:02d}.csv.gz"
            if f.exists():
                parts.append(pd.read_csv(f))
    df = pd.concat(parts, ignore_index=True)
    df["Datetime"] = pd.to_datetime(df["Datetime"], utc=True).dt.tz_localize(None)
    return df.sort_values("Datetime").reset_index(drop=True)


def resample(df, rule):
    d = df.set_index("Datetime")
    return d.resample(rule, label="left", closed="left").agg(
        {"Open": "first", "High": "max", "Low": "min", "Close": "last",
         "Volume": "sum"}).dropna().reset_index()


def atr(h, l, c, n=14):
    pc = np.concatenate([[c[0]], c[:-1]])
    tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
    out = np.full(len(c), np.nan)
    s = np.nan
    for i in range(len(c)):
        s = tr[i] if i == 0 or np.isnan(s) else (s * (n - 1) + tr[i]) / n
        out[i] = s
    return out


def run_symbol(sym, window):
    df5 = load_5m(sym, window)
    h1 = resample(df5, "1h")
    h4 = resample(df5, "4h")
    t0, t1 = WINDOWS[window]
    o, h, l, c = (h1.Open.values, h1.High.values, h1.Low.values, h1.Close.values)
    times = h1.Datetime.values
    a = atr(h, l, c)
    sma4 = pd.Series(h4.Close).rolling(50).mean().values
    # last completed 4H trend state mapped to each 1H bar (causal: use 4H
    # bars whose close time <= bar open)
    h4_close_time = h4.Datetime.values + np.timedelta64(4, "h")
    trend_up = np.zeros(len(h1), dtype=bool)
    j = 0
    for i in range(len(h1)):
        while j + 1 < len(h4) and h4_close_time[j + 1] <= times[i]:
            j += 1
        if h4_close_time[j] <= times[i] and not np.isnan(sma4[j]):
            trend_up[i] = h4.Close.values[j] > sma4[j]
    lo20 = pd.Series(l).rolling(20).min().shift(1).values   # prior 20 lows
    hi20 = pd.Series(h).rolling(20).max().shift(1).values   # prior 20 highs
    lo10 = pd.Series(l).rolling(10).min().shift(1).values
    cash, eq_curve, trades = 100.0, [], []
    pos = None
    cooldown = 0
    start_i = next(i for i, t in enumerate(times) if str(t)[:10] >= t0)
    for i in range(len(h1)):
        tt = str(times[i])[:10]
        if pos is not None:
            stop_hit = l[i] <= pos["stop"]
            chan_exit = (not np.isnan(lo10[i])) and c[i] < lo10[i]
            aged = i - pos["ei"] >= 720
            if stop_hit:
                px = pos["stop"] * (1 - SLIP)
                cash += pos["qty"] * px * (1 - FEE)
                trades.append({**pos["meta"], "exit_time": str(times[i]),
                               "exit_price": px, "exit_reason": "STOP",
                               "net_pnl": pos["qty"] * px * (1 - FEE) - pos["cost"]})
                pos, cooldown = None, 24
            elif chan_exit or aged:
                px = o[i + 1] * (1 - SLIP) if (chan_exit and i + 1 < len(h1)) else c[i] * (1 - SLIP)
                cash += pos["qty"] * px * (1 - FEE)
                trades.append({**pos["meta"], "exit_time": str(times[i]),
                               "exit_price": px,
                               "exit_reason": "CHANNEL" if chan_exit else "CAP",
                               "net_pnl": pos["qty"] * px * (1 - FEE) - pos["cost"]})
                pos, cooldown = None, 24
        mtm = cash if pos is None else cash + pos["qty"] * c[i]
        if tt >= t0 and tt <= t1:
            eq_curve.append((times[i], mtm))
        if pos is None and cooldown > 0:
            cooldown -= 1
        if pos is None and cooldown == 0 and tt >= t0 and tt <= t1 and i >= 2:
            variant = run_symbol.variant
            if variant == "br1":
                s = i - 1
                if np.isnan(hi20[s]) or np.isnan(a[s]) or not trend_up[s]:
                    continue
                if not (c[s] > hi20[s]):
                    continue
                entry = o[i] * (1 + SLIP)
                stop = entry - 2.0 * a[s]
                dist = entry - stop
                if dist <= 0 or dist / entry < 0.003 or dist / entry > 0.08:
                    continue
                risk_usd = 0.01 * cash
                qty = risk_usd / dist
                if qty * entry > cash:
                    qty = cash / entry
                    risk_usd = qty * dist
                if qty * entry < 10:
                    continue
                cost = qty * entry * (1 + FEE)
                if cost > cash:
                    continue
                cash -= cost
                pos = {"qty": qty, "stop": stop, "ei": i, "cost": cost,
                       "meta": {"symbol": sym, "entry_time": str(times[i]),
                                "entry_price": entry, "stop_price": stop,
                                "risk_usd": risk_usd}}
                continue
            # setup at i-2, confirmation at i-1, entry at open i (sr1)
            # sr2: reclaim bar at i-1, entry at open i (no confirmation)
            s, cf = (i - 1, i - 1) if variant == "sr2" else (i - 2, i - 1)
            if np.isnan(lo20[s]) or np.isnan(a[cf]) or not trend_up[cf]:
                continue
            swept = l[s] < lo20[s] and c[s] > lo20[s] and c[s] > o[s]
            confirmed = True if variant == "sr2" else c[cf] > h[s]
            if not (swept and confirmed):
                continue
            entry = o[i] * (1 + SLIP)
            stop = min(l[s], l[cf]) - 0.25 * a[cf]
            dist = entry - stop
            if dist <= 0 or dist / entry < 0.003 or dist / entry > 0.08:
                continue
            risk_usd = 0.01 * (cash)
            qty = risk_usd / dist
            if qty * entry > cash:            # spot cap, no leverage
                qty = cash / entry
                risk_usd = qty * dist
            if qty * entry < 10:
                continue
            cost = qty * entry * (1 + FEE)
            if cost > cash:
                continue
            cash -= cost
            pos = {"qty": qty, "stop": stop, "ei": i, "cost": cost,
                   "meta": {"symbol": sym, "entry_time": str(times[i]),
                            "entry_price": entry, "stop_price": stop,
                            "risk_usd": risk_usd}}
    eq = pd.Series(dict(eq_curve)).sort_index()
    return eq, trades


def main():
    window = sys.argv[1]
    tag = sys.argv[2] if len(sys.argv) > 2 else "sr1"
    OUT.mkdir(parents=True, exist_ok=True)
    run_symbol.variant = tag
    curves, all_trades = {}, []
    for s in BASE8:
        eq, tr = run_symbol(s, window)
        curves[s] = eq
        all_trades += tr
        print(f"{s}: trades={len(tr)} final={eq.iloc[-1]:.2f}", flush=True)
    E = pd.DataFrame(curves).ffill().dropna()
    basket = E.mean(axis=1)
    final = float(basket.iloc[-1])
    curve = basket.values
    dd = float(((np.maximum.accumulate(curve) - curve) / np.maximum.accumulate(curve)).max())
    cagr = (final / 100.0) ** (1 / YEARS[window]) - 1
    tr = pd.DataFrame(all_trades)
    tr.to_csv(OUT / f"{tag}__{window}_trades.csv", index=False)
    if len(tr):
        tr["R"] = tr.net_pnl / tr.risk_usd
        print({"window": window, "n": len(tr), "final": round(final, 2),
               "Calmar": round(cagr / dd, 2) if dd > 0 else None,
               "maxDD_pct": round(dd * 100, 2),
               "WR_pct": round(float((tr.net_pnl > 0).mean() * 100), 1),
               "sumR": round(float(tr.R.sum()), 1),
               "n_Rge5": int((tr.R >= 5).sum()), "n_Rge10": int((tr.R >= 10).sum()),
               "net_usd": round(float(tr.net_pnl.sum()) / len(BASE8), 2)}, flush=True)


if __name__ == "__main__":
    main()
