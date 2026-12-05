# Cognitive Brain PoC — Measured Results (isolated, descriptive only)

Protocol (both PoCs): repository Binance 5m -> 1h; memory 2023-2024,
walk-forward evaluation 2025+ every 24h, outcome horizon 72h, directional
agreement only. No signals, no PnL, no profitability claim. Evaluation
windows overlap (24h step < 72h horizon), so agreements are correlated
samples; differences of ~3pp are within/near noise (binomial SE ~1.9pp
before overlap inflation). Treat all numbers as feasibility evidence only.

## PoC v1 (poc_case_memory.py, BTCUSDT)
- Raw 5-feature windows + ruptures Pelt changepoint context, kNN-15.
- memory 17,374 cases; eval 687 windows.
- nearest-case agreement **0.515** | naive majority baseline **0.489**.

## PoC v2 (poc_case_memory_v2.py, BTCUSDT)
- STUMPY MASS z-normalised shape retrieval; ICT context = causal
  `ict_engine.displacement_trace` count in final 24h of each window
  (Binance single-price basis: bid=ask=OHLC, spread 0 — disclosed).
- Purged split: memory outcomes end before 2025-01-01 (17,399 cases).
- A naive baseline **0.489** (336/687)
- B shape-only kNN-15 **0.520** (357/687)
- C shape top-50 re-ranked by ICT context match **0.520** (357/687)

## Honest reading
Shape retrieval beats the naive baseline modestly and matches/slightly
exceeds v1 raw features. The ICT-context re-ranking as implemented added
nothing over shape alone on this sample. None of this is an edge; it is
evidence that the composition pipeline (data -> retrieval/ICT -> MIZAN
evidence) runs causally and can be measured. Next candidates: richer ICT
event features (not just counts), non-overlapping evaluation, multi-symbol
memory, and conformal calibration of agreement rates.
