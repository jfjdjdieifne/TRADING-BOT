# HALAL SPOT — Evidence-First Market Perception Architecture

**Status:** foundation implemented; research-only; not connected to order execution.  
**Current package:** `بوت الاستثمار/market_perception/`

## Design rule

The engine must preserve what the market printed separately from what a school of analysis thinks it means. A geometric gap is an observation. Calling it displacement, BOS-causing FVG, an order block or a trade setup is a claim that needs its own evidence and counter-evidence.

The perception layer is therefore an **evidence graph**, not a single weighted score and not a large local language model.

## Layers

1. **Raw facts** — normalized OHLCV bars, source identity, interval start/end, completeness, data-quality issues.
2. **Knowability** — each event has `occurred_at` and `known_at`. A pivot can occur at one bar and become knowable only after later confirmation. No event is available before `known_at`.
3. **Stable market objects** — swing pivots, liquidity pools, session levels, FVG zones, candidate origin candles, coherent dealing ranges. Each object has a stable ID and a lifecycle.
4. **Interactions** — wick breach, close reclaim, retest, acceptance, displacement, mitigation and invalidation are separate events. Repeated interactions keep the same pool ID but receive distinct interaction IDs.
5. **Causal relations** — `CAUSED`, `PRECEDES`, `SUPPORTS`, `CONTRADICTS`, `INVALIDATES`, `SAME_POOL`, `CONTEXT_FOR`. A causal edge is rejected unless its source was knowable before the effect occurred. `PRECEDES` records chronology without claiming causation.
6. **School-specific claims** — ICT/SMC, classical price action, Wyckoff, auction/market profile, volume-spread analysis, candlestick context and cross-asset SMT each submit evidence and counter-evidence. They do not overwrite raw facts or each other.
7. **Scenarios** — bullish, bearish, balanced or uncertain paths with explicit conditions, invalidations and relevant liquidity targets. No trade is a valid result.
8. **Execution boundary** — only a separately validated strategy may turn a scenario into an order. The perception layer itself cannot submit trades.

## Implemented foundation

`EvidenceEvent` records:
- event identity, symbol and timeframe;
- event occurrence and knowability timestamps;
- source bar index and source reference;
- side and price geometry;
- stable `pool_id` and unique `interaction_id`;
- additional raw attributes.

`EvidenceGraph`:
- rejects duplicate event IDs;
- rejects non-UTC or naive timestamps;
- rejects events whose knowability precedes their occurrence;
- rejects causal relations where the source was not knowable before the effect occurred;
- rejects claims that cite unknown or future evidence;
- creates a decision-time snapshot containing only evidence knowable by that time.

`EvidenceClaim` records the school, statement, support state, evidence IDs and counter-evidence IDs. It intentionally has no default confidence percentage.

`decision_from_claims` is conservative: empty or conflicting evidence returns `NO_TRADE`; it does not infer LONG/SHORT from a score.

## Why not a weighted confluence tensor?

A weighted score can hide contradictions: a weak or stale sweep can be numerically offset by unrelated evidence, and a high total can obscure that the supposed BOS happened before the FVG or that the level was already consumed. The graph preserves identity, sequence and disagreement. Any later ranking model must operate on this traceable graph and prove incremental value out of sample.

## Required next implementations

- Adapter from the independent OHLC event ledger to `EvidenceEvent` objects.
- Stable liquidity-pool IDs across pivot sensitivity variants and timeframes.
- Explicit breach/reclaim/acceptance lifecycle for each pool.
- Structural break candidate that references a previously confirmed opposing swing and records the close-through bar.
- Displacement event linked to the exact break leg, not merely an ATR score.
- FVG mitigation and invalidation events with known-at timestamps.
- Candidate order-block origin linked to the exact displacement leg and break.
- Coherent dealing-range pairs with chronological swing anchors.
- Separate interpreters for Wyckoff, auction/value, price action, volume-spread and SMT, each with its own counter-evidence.
- Prefix-invariance tests for every event and every derived attribute.

## Guardrails

- No strategy-v36 or V60 edits in this phase.
- No leverage or futures; eventual HALAL Spot execution remains long-only and cash-only.
- No arbitrary score threshold promoted to market truth.
- No training/validation/test contamination; setup-time snapshots must exclude future candles.
- No profitability claim until realistic execution and unseen chronological periods are tested.


## Threshold-free observations now implemented

`بوت الاستثمار/market_perception/observations.py` adds a second foundation alongside the evidence graph:

- Candle geometry: body, full range, upper/lower wicks, body/range fraction, close location, range/ATR, volume multiple.
- Exact candle relationships: inside bar, outside bar, bullish engulfing and bearish engulfing. These are geometric observations, not entry signals.
- Swing sequence: compares the latest two *confirmed and already knowable* swing highs and lows to describe higher-high/higher-low, lower-high/lower-low, mixed, partial or insufficient structure.
- Volume effort/result: prior same-time-slot median, relative volume, empirical percentile, spread/ATR and body/range. It reports measurements without an RVOL or body threshold.
- SMT candidates: compares aligned confirmed pivot pairs across two markets and records exactly which market made or failed to make a new extreme. The caller must provide time-aligned pivots; no correlation threshold is invented here.

These observations can support separate Price Action, Wyckoff, Volume-Spread and SMT interpretations. The module does not issue a BUY/SELL decision and does not collapse measurements into a confluence score.


## First raw-OHLC evidence-graph build — successful

The first adapter pass generated 13 decision-time graphs from the independent structure/FVG ledger and the exact engine setup snapshots.

- Workflow: https://github.com/jfjdjdieifne/TRADING-BOT/actions/runs/48601679622
- Artifact ID: `16433295019`
- SHA256: `ef307af0eff433c279bb551f68ee581e3490d90d4cb5f56f754232be07d567d7`
- 13 graphs; 264,754 events; 167,774 relations; 167,518 evidence claims.
- Each graph is cut at the exact setup timestamp; all included events are knowable by that cutoff.
- Every graph explicitly returns `NO_TRADE`: this is an evidence archive, not an execution strategy.

The graph uses `PRECEDES` to represent chronology and `CONTEXT_FOR` to link reference pivots, interactions and origin candidates. It does not claim `CAUSED` for a sweep-to-MSS or FVG-to-BOS relationship unless the source was knowable strictly before the effect occurred. This is intentional restraint: temporal sequence is not proof of causation.

The artifact also includes the full raw independent ledger, live engine box tape, exact tradebook/setup contexts, case reconciliation CSV, 13 annotated charts, and the legacy perception future-mutation audit.


## Coherent-range, Wyckoff-like and auction observations

`بوت الاستثمار/market_perception/range_interpretations.py` adds an explicit `CoherentRange` object anchored to a named low pivot and high pivot, with both pivots' knowability timestamps plus a non-empty pairing method and pairing evidence IDs. It refuses to form the range before both anchors are knowable or interpret an interaction before the range itself was knowable. It does not auto-pair unrelated latest highs/lows.

It distinguishes:
- wick below range low followed by close back above: `SPRING_LIKE_CANDIDATE` / lower-boundary rejection candidate;
- wick above range high followed by close back below: `UPTHRUST_LIKE_CANDIDATE` / upper-boundary rejection candidate;
- close outside range: close-outside candidate, **not** acceptance until follow-through is observed;
- price remaining inside: range rotation.

These are candidates, not confirmed Wyckoff springs/upthrusts or auction acceptance. The module uses exact boundary relationships and requires later follow-through for promotion; it does not use fixed wick, volume or ATR cutoffs.


## Separate school interpreters

`بوت الاستثمار/market_perception/school_views.py` now turns shared observations into separate, traceable views:

- **Price Action:** higher-high/higher-low, lower-high/lower-low, partial or mixed structure.
- **Wyckoff:** spring-like and upthrust-like *candidates* only when a coherent range boundary was actually rejected; later hold/retest/follow-through is explicitly required before promotion.
- **Auction:** range rotation, boundary rejection and close-outside candidates; one close outside is not called acceptance.
- **Volume Spread:** reports effort/result measurements (same-slot volume, percentile, spread/ATR, body/range) without a single ratio threshold.
- **SMT:** states which aligned market made or failed to make a new extreme and keeps the requirement for time-aligned confirmed pivots explicit.

Each view becomes an `EvidenceClaim` with its own school name and event IDs. A school cannot overwrite another school's interpretation; disagreement remains visible in the graph.


## Multi-school case-summary builder

`بوت الاستثمار/tools/build_multi_school_case_summaries.py` now applies the observation and school-view modules to the 13 setup-time cases using raw OHLCV:

- Price Action swing sequences on 4H, 1H, 15M and 5M, with K=2/3/5 retained as sensitivity variants.
- Last complete candle geometry and same-UTC-slot volume-spread descriptors, using only bars knowable by setup time.
- SMT candidate comparisons on 4H and 1H between each market and its candidate peer (BTC/ETH or alt/BTC), with both markets' pivot timestamps exported so alignment can be judged rather than assumed.
- Range/Wyckoff interpretation is explicitly marked not evaluated until a defensible coherent range context is built; it is not inferred from an arbitrary latest high/low pair.

No score, universal threshold or trading recommendation is produced. All case outputs remain `NO_TRADE` research snapshots.


### Scope boundaries for these school views

- The current Auction view is range-location/acceptance-rejection observation, **not** a full Market Profile or true volume-at-price calculation. OHLCV candle volume cannot reveal the exact traded volume distribution inside each candle.
- SMT output is a candidate peer divergence. It does not assume every altcoin is stably correlated with BTC; the peer relationship and exact pivot-time separation are exported for review.
- Wyckoff outputs are spring-like/upthrust-like candidates only. A confirmed campaign phase requires a larger trading-range narrative, effort/result and later follow-through.
