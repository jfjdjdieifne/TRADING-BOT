# HALAL SPOT — Market Perception Foundation (V0.1)

**Status: IMPLEMENTED — PENDING REPOSITORY VALIDATION**

This package is the isolated perception foundation for the new HALAL SPOT
engine. It does not modify the existing champion strategy, V60, V67, frozen
books, or the separate project/trading_project research system.

## Purpose

Build a market-understanding system that represents what OHLCV actually
shows, what the engine derives from those facts, what it interprets, and what
it merely hypothesizes. This package is not a strategy and emits no BUY/SELL
signals, scores, probabilities, or profitability claims.

## First increment

- Immutable UTC information-time and OHLCV contracts.
- Explicit epistemic classes: observed fact, derived fact, interpretation,
  hypothesis, and unavailable.
- Source provenance required for observed facts.
- Confidence is allowed only on interpretations and hypotheses, never raw
  observed facts.
- Strict chronological input validation: no silent sorting, deduplication,
  or repair.
- As-of projections expose only records available by the requested time.
- A broad ICT vocabulary registry whose entries remain explicitly
  UNREVIEWED and NOT_IMPLEMENTED until source dossiers and detector contracts
  are completed.

## Non-negotiable invariants

1. No future information: availability time, not candle label alone, governs
   visibility.
2. OHLC does not reveal tick-by-tick intrabar order, resting orders, intent,
   or institutional identity.
3. Facts, derivations, interpretations, and hypotheses remain separate.
4. No arbitrary price, ATR, or percentage tolerances are introduced by this
   layer.
5. Missing evidence is not bearish evidence; UNAVAILABLE is not zero.
6. No detector is ICT-source-verified merely because it uses an ICT label.
7. No strategy or execution integration until perception contracts and
   detectors pass independent replay and generalization audits.

## Next increments

1. Source-backed concept dossiers with conflicting variants and explicit
   confidence in attribution.
2. Causal swing, path, and range observations without premature market labels.
3. Liquidity and structure event candidates with complete lifecycle and
   falsification records.
4. Multi-timeframe availability alignment and intermarket relationships.
5. Contextual interpretation graph, competing scenarios, and outcome-blind
   replay evaluation.

The existing project/trading_project modules are reference material only.
This package has no runtime dependency on them and must not silently import
or mutate their CLOSED contracts.
