#!/usr/bin/env python3
"""Isolated Proof of Concept (NOT part of the trading system, no signals):
walk-forward case-based memory + causal changepoint context over the
repository's own Binance 5m data, emitting descriptive evidence into
MIZAN. Memory is built ONLY from the past; evaluation windows are strictly
later (walk-forward). Outcomes are recorded descriptively; no PnL, no
entries, no claim of profitability."""
from __future__ import annotations
import glob, sys
from pathlib import Path
import numpy as np, pandas as pd, ruptures as rpt

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from trading_system.mizan_lang import (build_evidence_context, compile_program,
                                       evaluate_concept, parse_source)

W, H = 168, 72  # trailing window / outcome horizon in 1h bars

def load_1h(symbol: str) -> pd.Series:
    files = sorted(glob.glob(str(ROOT.parents[1] / "halal_spot" / "data" /
                                 "binance_5m" / f"{symbol}_5m" / "*.csv.gz")))
    df = pd.concat([pd.read_csv(f, usecols=["Datetime", "Close"],
                                parse_dates=["Datetime"]) for f in files])
    s = df.set_index("Datetime")["Close"].resample("1h").last().dropna()
    return s

def main(symbol="BTCUSDT"):
    close = load_1h(symbol); ret = np.log(close / close.shift(1)).dropna()
    idx = ret.index; r = ret.values
    mem_X, mem_y = [], []
    ev_X, ev_y = [], []
    split = pd.Timestamp("2025-01-01", tz="UTC")
    for t in range(W, len(r) - H):
        win = r[t - W + 1: t + 1]
        seg = rpt.Pelt(model="rbf", min_size=24).fit_predict(win, pen=10)
        f = np.array([win.mean(), win.std(), win.sum(), (win > 0).mean(),
                      len(seg) - 1], dtype=float)
        out = r[t + 1: t + 1 + H].sum()
        y = 1 if out > 0 else -1
        (mem_X, mem_y) if idx[t] < split else (ev_X, ev_y)
        (mem_X if idx[t] < split else ev_X).append(f)
        (mem_y if idx[t] < split else ev_y).append(y)
    mem_X, mem_y = np.array(mem_X), np.array(mem_y)
    ev_X, ev_y = np.array(ev_X), np.array(ev_y)
    mu, sd = mem_X.mean(0), mem_X.std(0) + 1e-12
    M = (mem_X - mu) / sd
    agree, base_agree, used = 0, 0, 0
    for i in range(0, len(ev_X), 24):
        d = ((M - (ev_X[i] - mu) / sd) ** 2).sum(1)
        nn = np.argsort(d)[:15]
        pred = 1 if mem_y[nn].mean() > 0 else -1
        base = 1 if mem_y.mean() > 0 else -1
        agree += pred == ev_y[i]; base_agree += base == ev_y[i]; used += 1
    print(f"symbol={symbol} memory_cases={len(mem_y)} (2023-2024) "
          f"eval_windows={used} (2025+, every 24h, walk-forward)")
    print(f"nearest-case directional agreement: {agree/used:.3f} "
          f"| naive memory-majority baseline: {base_agree/used:.3f}")
    d = ((M - (ev_X[0] - mu) / sd) ** 2).sum(1); nn = np.argsort(d)[:15]
    ctx = build_evidence_context(symbol, 0, [
        {"name": "analogous_cases_bullish", "value": bool(mem_y[nn].mean() > 0),
         "provenance_id": "poc_case_memory:knn15"},
        {"name": "regime_breaks_present", "value": bool(ev_X[0][4] > 0),
         "provenance_id": "ruptures:Pelt(rbf,pen=10) trailing-window only"},
        {"name": "context_available", "value": True}])
    src = '''LANGUAGE MIZAN VERSION "0.1"
CONCEPT case_context VERSION "0.1" {
    INPUT analogous_cases_bullish
    INPUT regime_breaks_present
    INPUT context_available
    RULE candidate:
        WHEN analogous_cases_bullish
    RULE strengthened:
        WHEN candidate
        AND regime_breaks_present
    UNKNOWN_IF context_available IS UNKNOWN
}'''
    ev = evaluate_concept(compile_program(parse_source(src)), "case_context", ctx)
    print("MIZAN composition demo -> state:", ev.state.value,
          "| trace:", " ; ".join(ev.explanation_trace))

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "BTCUSDT")
