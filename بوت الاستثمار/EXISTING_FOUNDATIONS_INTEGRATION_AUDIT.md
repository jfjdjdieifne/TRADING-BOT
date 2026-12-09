# HALAL SPOT — Existing Foundations Reuse & Integration Audit

**Status:** AUDIT / ARCHITECTURE GATE — no strategy changes authorized by this document  
**Branch:** `arena/32ffea77-trading-bot`  
**Audit basis:** repository source and design/closure artifacts inspected at the branch head preceding this audit commit.  
**Purpose:** prevent duplicate engines, duplicated causal clocks, arbitrary thresholds, and unsupported ICT operationalizations.

## 1. Binding engineering decision

HALAL SPOT will be developed by **composing and adapting existing verified foundations**, not by creating a parallel market-perception stack.

The new `بوت الاستثمار/market_perception/` package previously added as an initial experiment duplicated existing concepts and was removed in commit `40ad750`. It must not be recreated under another name.

No new causal timestamp model, OHLCV contract, swing engine, wave engine, state graph, ICT detector registry, or trade-lifecycle engine is to be introduced until the repository audit proves a concrete missing capability and documents why an existing component cannot provide it.

## 2. Existing foundation inventory

### A. HALAL SPOT causal primitives and zero-lookahead tests

- `بوت الاستثمار/engine/causal_primitives.py`
- `بوت الاستثمار/tests/test_zero_lookahead.py`
- `بوت الاستثمار/reference/test_v4_zero_lookahead.py`

The existing primitives include causal timeframe resampling, swing confirmation with origin/confirmation separation, causal ATR, causal HTF structure, and session-time helpers. The zero-lookahead suite documents:
- prefix-invariant causal resampling;
- full-backtest prefix invariance for closed trades, open-position setup, and equity;
- causal timing checks and deterministic split-run comparisons.

**Boundary:** these tests establish specific software/data invariants for the tested path and dataset. They do not prove that every downstream ICT interpretation is correct, that all market conditions are represented, or that a strategy has positive expectancy.

**Known audit item:** `load_asset_ohlcv` in `causal_primitives.py` sorts and drops duplicate timestamps. That ingestion behavior needs a separate data-integrity review; it must not be silently generalized as the canonical policy for all new inputs.

### B. Canonical information-time and causal availability foundation

- `project/trading_project/src/trading_system/research/information_time.py`
- `project/trading_project/src/trading_system/market_understanding/availability.py`
- `project/trading_project/src/trading_system/market_understanding/contracts.py`
- `project/trading_project/src/trading_system/market_understanding/records.py`

The project already has a CLOSED `InformationKey` authority and explicit availability rules. The implementation distinguishes origin from availability, rejects illegal/cross-timeline references, preserves typed missing states, rejects unproven chronology, and uses immutable published records/events.

**Integration rule:** no second causal clock. Any adapter must preserve the canonical `InformationKey` semantics, including timeline, phase, and comparability. Never infer market chronology from row order, serialization sequence, or an OHLC candle's internal path.

### C. Market Understanding Foundation (MUF V1)

Existing modules include:
- S1 factual price-path representation: `market_understanding/price_path.py`
- S2 detector witnesses: `market_understanding/detector_witness.py`
- S5 candidate wave representation and structural qualification: `market_understanding/wave_representation.py`
- S6 factual state graph and descriptor registry: `market_understanding/state_graph.py`
- S8/S8.5 estimands and development evaluation: `market_understanding/estimand_catalog.py`
- S13–S15 final-evaluation governance, exposure ledger, and reality/causal diagnostics: `market_understanding/final_evaluation_and_reality.py`

The master design `deliverables/36_MARKET_UNDERSTANDING_FOUNDATION_V1_MASTER_DESIGN.md` requires:
- no repainting, centered/future windows, or invented intrabar chronology;
- separate origin and lawful availability;
- no confirmed terminal endpoint while a wave is forming;
- no arbitrary thresholds;
- explicit NOT_CONFIGURED / unavailable states;
- PROXY and ACTUAL kept separate;
- append-only corrections to closed artifacts.

The existence of source modules and closure artifacts must not be mistaken for proof that every conceptual layer is universally validated or production-ready. Each module's accepted release record, test scope, dataset role, and remaining research debt must be checked before reuse.

### D. Existing ICT engine

- `project/trading_project/src/trading_system/ict_engine/`

Existing modules cover causal input handling, data, swings, liquidity, displacement, gaps, order blocks, ranges, HTF context, sessions, market status, predictions, waiting, management, narration, and score/variant ledgers. A dedicated test suite exists alongside these modules.

Examples of existing behavior that must be reused or explicitly audited rather than recreated:
- `swings.py`: immediate-neighbour market-bar swing candidates, explicitly labeled as an engineering hypothesis rather than a universal swing hierarchy.
- `liquidity.py`: old-extreme and relative-equal-pair pools, lifecycle events such as FORMED / TAKEN / RETURNED_INSIDE, with no arbitrary equality cutoff in the documented implementation.
- `causal.py`: executable prefix-invariance assertion for per-bar traces.

A detector's existence does not certify that its source attribution is complete, its operational definition is universally canonical, or that it predicts profitable trades.

### E. Existing ICT causal recommendation and trade lifecycle

- `project/trading_project/src/trading_system/recommendation/causal_ict_lifecycle.py`
- `project/trading_project/tests/test_causal_ict_lifecycle.py`
- `project/trading_project/docs/releases/MILESTONE_CAUSAL_ICT_LIFECYCLE_V1_CLOSED.md`
- `deliverables/81_CAUSAL_ICT_RECOMMENDATION_AND_DYNAMIC_LIFECYCLE_DESIGN.md`
- `deliverables/82_CAUSAL_ICT_RECOMMENDATION_AND_DYNAMIC_LIFECYCLE_CLOSURE_REPORT.md`

The closure report records 20/20 dedicated tests passed and 8/8 adversarial mutations killed. The module already contains causal multi-timeframe confluence, structural invalidation, explicit caller-supplied risk/qualification contracts, competing-risk accounting, target ladders, and a bar-by-bar position lifecycle.

**Critical distinction:** a closed software contract and mutation battery are not a profitability certificate, a live-exchange execution certification, or proof that all numeric contract inputs are appropriate for HALAL SPOT. Preserve its explicit configuration boundary; do not copy illustrative 1%, 3R, 10R+, or rank examples into defaults.

### F. Existing contextual analysis and decision layer

- `project/trading_project/src/trading_system/research/contextual_selection/analysis_lifecycle.py`
- `project/trading_project/src/trading_system/research/contextual_selection/decision_layer.py`

The analysis lifecycle already builds on existing structural references, falsifiers, swing evidence, and immutable interpretation records. It aligns multi-timeframe material by availability and preserves unavailable evidence. The decision layer explicitly rejects fixed market recipes, arbitrary thresholds, invented weights, and random tie-breaks; it retains opposing evidence and names a discriminating next event.

Its own contract labels selection quality NOT_ESTABLISHED and contextual rankings provisional-unvalidated. This is an analytical foundation, not an already proven trading edge.

### G. Existing ICT knowledge corpus

- `project/trading_project/docs/research/huddleston_study/harvest/distill/knowledge_pack.jsonl`
- `project/trading_project/docs/research/huddleston_study/harvest/distill/understanding/u2-all-20261106/concepts/`
- `.../comparisons_by_concept.md`
- `.../concept_inventory.tsv`

The corpus contains source labels, claim IDs, concepts, relationships, examples, comparative claims, and explicit operationalization gaps. It distinguishes Michael's words from secondary explainers and engineering hypotheses.

**Source rule:** a concept with `NOT_IN_SOURCES`, unresolved conflict, or missing operationalization must remain unresolved. Do not invent a detector definition and attribute it to ICT. Keep source version, exact claim IDs, and disagreement visible.

## 3. Architecture boundary: two existing stacks, not one interchangeable package

The repository contains both:
1. the HALAL SPOT research/backtest stack under `بوت الاستثمار/`; and
2. the broader `project/trading_project/` research system with MUF, ICT, and contextual reasoning modules.

They are related research assets but are not automatically one importable runtime. Before connecting them, audit package boundaries, dependencies, data schemas, time semantics, source identities, test fixtures, and licensing/provenance. Prefer a narrow, typed adapter over copying code or importing an entire research tree into the HALAL SPOT runtime.

V60 and frozen baselines remain untouched. No strategy integration occurs during this audit gate.

## 4. Required integration work before any new detector or strategy code

1. **Repository dependency map:** map public APIs, imports, schemas, and test ownership for the two stacks.
2. **Causality contract crosswalk:** prove that HALAL SPOT's causal primitives can be represented through the canonical information-time semantics without losing origin, availability, phase, or tie ambiguity.
3. **Data lineage and integrity review:** verify exchange, symbol, interval, timestamp convention, candle completeness, duplicate handling, zero-volume/filler semantics, and known anomalies. Do not silently repair source data.
4. **Detector reality audit:** for each existing ICT detector, record source basis, implemented behavior, known limitations, test cases, causal availability, and whether it is a candidate, witness, derived fact, or interpretation.
5. **Knowledge-to-code traceability:** link each operational rule to exact source claim IDs and a versioned concept dossier. Mark unsupported or conflicting claims as unresolved.
6. **Contextual composition design:** reuse existing state graph, wave representation, liquidity lifecycle, HTF alignment, analysis lifecycle, and decision layer. Add only missing glue/adapter code.
7. **Adversarial replay:** true examples, false lookalikes, ambiguous OHLC cases, ties, missing data, gaps, session transitions, and prefix truncation. Every expected label must be justified independently of future outcome.
8. **HALAL SPOT suitability gate:** only after the above, decide which existing components are compatible with spot long-only, cash-only, multi-day holding and which require an explicit adapter or are out of scope.

## 5. No-magic-number policy

A numeric parameter is admissible only when its role and provenance are explicit:
- a mathematical/schema constant required by the contract;
- an exchange/source fact;
- a user-owned risk or execution setting;
- an empirically estimated quantity with a declared training population, method, uncertainty, and frozen version;
- or an explicitly unresolved `NOT_CONFIGURED` field.

ATR, percentage, candle count, equality tolerance, swing scale, rank boundary, reward/risk hurdle, and session window must never be added merely because they are convenient. A sourced ICT teaching example is not automatically a universal machine threshold.

## 6. Evidence and readiness labels

Every component must be classified independently:
- **SOURCE-VERIFIED:** traceable to primary/source evidence with variants recorded.
- **IMPLEMENTED:** code exists and matches the declared operational contract.
- **CAUSALLY-TESTED:** availability and prefix-invariance tests cover the claimed path.
- **REAL-DATA-TESTED:** tested on identified, auditable real market data.
- **ADVERSARIALLY-TESTED:** mutations and false-lookalike cases challenge the contract.
- **GENERALIZATION-TESTED:** held-out assets, periods, and market regimes.
- **EDGE-VALIDATED:** preregistered out-of-sample economic results after realistic spot costs.

These labels are not interchangeable. Passing one does not imply the next.

## 7. Explicit non-goals of this audit commit

- No new trading strategy or signal.
- No new swing, liquidity, FVG, BOS, MSS, or ICT detector.
- No new OHLCV/InformationKey/causality framework.
- No arbitrary ATR or percentage filters.
- No changes to V60, V67 historical artifacts, frozen baselines, or `main`.
- No claim of profitability or human-equivalent chart understanding.

## 8. Next authorized engineering increment

The next increment is a **read-only integration map and contract crosswalk** with exact file/function/API references and test evidence. Its output must identify the single existing implementation to call for each capability, the exact adapter (if any), and the tests needed to prove semantic equivalence. Only after that review should the first missing capability be implemented.

**Decision rule:** if an existing component already satisfies the required contract, reuse it unchanged. If it partially satisfies it, extend it additively with backward-compatible tests. If it cannot satisfy it, document the failure with a reproducible counterexample before proposing a replacement.
