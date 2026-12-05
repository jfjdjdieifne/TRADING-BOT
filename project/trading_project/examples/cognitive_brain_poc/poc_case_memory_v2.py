#!/usr/bin/env python3
"""PoC v2 (isolated; no signals, no PnL): shape-based case retrieval with
STUMPY's MASS distance profile + ICT displacement context from this
repository's own causal ict_engine, under the same walk-forward protocol
as poc_case_memory.py (memory 2023-2024 with outcomes purged to end
before 2025-01-01; evaluation on 2025+, every 24h, horizon 72h).

Arms compared on identical evaluation windows:
  A  naive memory-majority baseline
  B  shape-only retrieval (MASS z-normalised distance, k=15 vote)
  C  shape retrieval (top-50) re-ranked by ICT displacement-context match
     with the query window, then k=15 vote
Candle basis: Binance spot is single-price, so bid=ask=OHLC and spread=0
(disclosed; the detector's swing/displacement logic is price-only here).
"""
from __future__ import annotations
import glob, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np, pandas as pd
import stumpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from trading_system.ict_engine.data import Candle
from trading_system.ict_engine.displacement import displacement_trace

W, H, K = 72, 72, 15

def load_1h(symbol: str) -> pd.DataFrame:
    files = sorted(glob.glob(str(ROOT.parents[1] / "halal_spot" / "data" /
                                 "binance_5m" / f"{symbol}_5m" / "*.csv.gz")))
    df = pd.concat([pd.read_csv(f, parse_dates=["Datetime"]) for f in files])
    g = df.set_index("Datetime").resample("1h").agg(
        Open=("Open", "first"), High=("High", "max"), Low=("Low", "min"),
        Close=("Close", "last")).dropna()
    return g

def displacement_flags(g: pd.DataFrame) -> np.ndarray:
    candles = []
    for ts, row in g.iterrows():
        candles.append(Candle(
            start=ts.to_pydatetime(), bid_open=row.Open, bid_high=row.High,
            bid_low=row.Low, bid_close=row.Close, bid_volume=0.0,
            ask_open=row.Open, ask_high=row.High, ask_low=row.Low,
            ask_close=row.Close, ask_volume=0.0, spread_open=0.0,
            spread_open_pips=0.0, spread_high=0.0, spread_high_pips=0.0,
            spread_low=0.0, spread_low_pips=0.0, spread_close=0.0,
            spread_close_pips=0.0))
    trace = displacement_trace(tuple(candles))
    return np.array([1 if o.is_displacement else 0 for o in trace])

def main(symbol="BTCUSDT"):
    g = load_1h(symbol)
    disp = displacement_flags(g)
    close = g["Close"].values; idx = g.index
    ret = np.zeros(len(close)); ret[1:] = np.log(close[1:] / close[:-1])
    split = idx.get_indexer([pd.Timestamp("2025-01-01", tz="UTC")])[0]
    mem_end = split - H                      # purge: outcomes end pre-2025
    mem_ret = ret[:mem_end]
    # memory case outcomes + ICT context (displacement in final 24h)
    def ctx(t):  # t = decision index (window = ret[t-W+1 .. t])
        return int(disp[t - 23: t + 1].sum())
    mem_ctx = np.array([ctx(t) for t in range(W, mem_end)])
    mem_y = np.array([1 if ret[t + 1: t + 1 + H].sum() > 0 else -1
                      for t in range(W, mem_end)])
    base = 1 if mem_y.mean() > 0 else -1
    hits = {"A_baseline": 0, "B_shape": 0, "C_shape_ict": 0}
    used = 0
    for t in range(split, len(ret) - H, 24):
        query = ret[t - W + 1: t + 1]
        profile = stumpy.core.mass(query, mem_ret)   # MASS distance profile
        order = np.argsort(profile)
        # case index t_i (decision) corresponds to profile pos t_i - W + 1
        def vote(order_idx, k):
            ys = [mem_y[p] for p in order_idx
                  if 0 <= p + W - 1 - W < len(mem_y)][:k]
            return 1 if np.mean(ys) > 0 else -1
        cand = [p for p in order if W - 1 <= p + 0 and (p) < len(mem_y)]
        y = 1 if ret[t + 1: t + 1 + H].sum() > 0 else -1
        q_ctx = ctx(t)
        top50 = cand[:50]
        ict_ranked = sorted(top50, key=lambda p: (
            abs(mem_ctx[p] - q_ctx), profile[p]))
        hits["A_baseline"] += base == y
        hits["B_shape"] += vote(cand, K) == y
        hits["C_shape_ict"] += vote(ict_ranked, K) == y
        used += 1
    print(f"symbol={symbol} memory_cases={len(mem_y)} (purged, outcomes end "
          f"pre-2025) eval_windows={used} (2025+, step 24h, horizon {H}h)")
    for arm, h in hits.items():
        print(f"  {arm}: directional agreement {h/used:.3f} ({h}/{used})")
    print("reference PoC v1 (raw features + ruptures context): 0.515 "
          "| v1 baseline: 0.489 (same protocol family; v2 split is purged)")

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "BTCUSDT")
