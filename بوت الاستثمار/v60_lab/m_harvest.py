#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""m_harvest.py -- M_Harvest: 1H Altcoin Swing Harvester (owner-ordered
development module, 2026-11-17). SEPARATE sub-engine inside v60_lab;
it does NOT touch the frozen reference engine or the v60-final tag.

Pre-registered rule set (written before any run, DECISIONS D15):
  universe   : SOL, NEAR, AVAX, ADA, LINK, DOT (high-volatility basket)
  structure  : STRUCT_TF = 1h (completed 1h bars only)
  sweep      : a completed 1h bar whose LOW takes out the lowest low of
               the prior 20 completed 1h bars and whose CLOSE reclaims
               that level (1H Sweep of Local Lows)
  confirm    : 15m CISD within the next 8 completed 15m bars -- a bullish
               15m close above the OPEN of the first candle of the most
               recent consecutive down-close (close<open) run
  entry      : NEXT 15m bar open (decision at close, execution next bar),
               buy slippage +2bps; fee 10bps per side
  stop       : swept 1h low minus 0.10% buffer; skip if risk distance
               outside [0.3%, 6%] of entry
  TP1 (+2.0R): close 50% for cash immediately, stop -> entry + 0.2R
  TP2        : close the rest at the first of (+3.5R) or (first 1h
               structural resistance = highest high of the prior 20
               completed 1h bars at entry, if above entry)
  stop-first : if stop and a TP level are both inside one 15m bar, the
               stop is assumed hit first (conservative)
  one open position per symbol; signals while in a trade are ignored.

Candidate trades are generated per symbol first (price-level R maths,
no money), then run_dual_frequency.py applies the seat rules in strict
chronological order. Causality: every input bar is completed before
the decision that uses it.
"""
from __future__ import annotations
import numpy as np
import pandas as pd

BASKET = ["SOLUSDT", "NEARUSDT", "AVAXUSDT", "ADAUSDT", "LINKUSDT", "DOTUSDT"]
FEE = 10 / 10000.0
SLIP = 2 / 10000.0
LOOKBACK_1H = 20
CISD_WINDOW_15M = 8
RISK_MIN, RISK_MAX = 0.003, 0.06
TP1_R, TP1_FRAC, BE_R = 2.0, 0.5, 0.2
TP2_R = 3.5


def resample(df5: pd.DataFrame, rule: str) -> pd.DataFrame:
    d = df5.set_index("Datetime").sort_index()
    o = d["Open"].resample(rule, label="left", closed="left").first()
    h = d["High"].resample(rule, label="left", closed="left").max()
    l = d["Low"].resample(rule, label="left", closed="left").min()
    c = d["Close"].resample(rule, label="left", closed="left").last()
    v = d["Volume"].resample(rule, label="left", closed="left").sum()
    out = pd.DataFrame({"Open": o, "High": h, "Low": l, "Close": c, "Volume": v})
    return out.dropna().reset_index()


def _cisd_level(c15: np.ndarray, o15: np.ndarray, upto: int) -> float:
    """Open of the first candle of the most recent down-close run that
    ends at or before `upto` (search back at most 16 bars)."""
    j = upto
    while j >= 0 and not (c15[j] < o15[j]):
        j -= 1
    if j < 0:
        return np.nan
    k = j
    while k - 1 >= 0 and c15[k - 1] < o15[k - 1] and j - k < 16:
        k -= 1
    return float(o15[k])


def candidates(df5: pd.DataFrame, symbol: str) -> list[dict]:
    h1 = resample(df5, "1h")
    m15 = resample(df5, "15min")
    if len(h1) < 200 or len(m15) < 500:
        return []
    H, L, C = h1.High.values, h1.Low.values, h1.Close.values
    t1 = h1.Datetime.values
    o15, h15, l15, c15 = m15.Open.values, m15.High.values, m15.Low.values, m15.Close.values
    t15 = m15.Datetime.values
    out, busy_until = [], -1
    for i in range(LOOKBACK_1H, len(h1)):
        # sweep bar i completed at t1[i]+1h; only act after that
        local_low = L[i - LOOKBACK_1H:i].min()
        if not (L[i] < local_low and C[i] > local_low):
            continue
        sweep_low = float(L[i])
        res_level = float(H[i - LOOKBACK_1H:i].max())
        start = int(np.searchsorted(t15, t1[i] + np.timedelta64(1, "h")))
        sig = -1
        for j in range(max(start, 1), min(start + CISD_WINDOW_15M, len(m15) - 1)):
            if j <= busy_until:
                break
            lvl = _cisd_level(c15, o15, j - 1)
            if not np.isnan(lvl) and c15[j] > lvl and c15[j] > o15[j]:
                sig = j
                break
        if sig < 0:
            continue
        e = sig + 1                                   # next 15m bar
        entry = float(o15[e]) * (1 + SLIP)
        stop = sweep_low * (1 - 0.001)
        risk = entry - stop
        if risk <= 0 or not (RISK_MIN <= risk / entry <= RISK_MAX):
            continue
        tp1 = entry + TP1_R * risk
        tp2 = entry + TP2_R * risk
        cur_stop, frac_left, legs, exit_t, reason = stop, 1.0, [], None, "END"
        k = e
        while k < len(m15):
            lo, hi = float(l15[k]), float(h15[k])
            if lo <= cur_stop:                        # stop first, always
                px = cur_stop * (1 - SLIP)
                legs.append((frac_left, px, str(pd.Timestamp(t15[k])), "STOP" if frac_left == 1.0 else "STOP_BE"))
                exit_t, reason = str(pd.Timestamp(t15[k])), legs[-1][3]
                frac_left = 0.0
                break
            if frac_left == 1.0 and hi >= tp1:
                px = tp1 * (1 - SLIP)
                legs.append((TP1_FRAC, px, str(pd.Timestamp(t15[k])), "TP1"))
                frac_left = 1.0 - TP1_FRAC
                cur_stop = entry + BE_R * risk        # cash-lock stop
            hit_res = res_level > entry and hi >= res_level
            if hi >= tp2 or hit_res:
                px = (tp2 if hi >= tp2 and (not hit_res or tp2 <= res_level) else res_level) * (1 - SLIP)
                legs.append((frac_left, px, str(pd.Timestamp(t15[k])), "TP2_R" if px >= tp2 * (1 - SLIP) - 1e-12 else "TP2_RES"))
                exit_t, reason = str(pd.Timestamp(t15[k])), legs[-1][3]
                frac_left = 0.0
                break
            k += 1
        if frac_left > 0:                             # ran out of data
            px = float(c15[-1]) * (1 - SLIP)
            legs.append((frac_left, px, str(pd.Timestamp(t15[-1])), "END"))
            exit_t = str(pd.Timestamp(t15[-1]))
        if not legs:
            continue
        busy_until = int(np.searchsorted(t15, np.datetime64(exit_t)))
        pnl_frac, r_mult = 0.0, 0.0
        for frac, px, _t, _r in legs:
            pnl_frac += frac * (px / entry - 1.0)
            r_mult += frac * (px - entry) / risk
        pnl_frac -= 2 * FEE                            # in+out on full size approx
        out.append(dict(symbol=symbol, entry_time=str(pd.Timestamp(t15[e])),
                        exit_time=exit_t, entry_px=entry, stop_px=stop,
                        risk_frac=risk / entry, pnl_frac=float(pnl_frac),
                        R=float(r_mult), legs=";".join(f"{r}:{f}@{p:.6g}" for f, p, _t, r in legs),
                        exit_reason=reason))
    return out
