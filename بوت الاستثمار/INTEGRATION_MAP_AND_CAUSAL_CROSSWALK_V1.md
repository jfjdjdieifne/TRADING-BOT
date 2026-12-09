# HALAL SPOT — Existing Systems Integration Map & Causal Contract Crosswalk V1

**Status:** READ-ONLY ARCHITECTURE / CONTRACT AUDIT  
**Branch:** `arena/32ffea77-trading-bot`  
**Audit HEAD:** `1b5395ac98880935812386090bedc0b6c63c87b4`  
**Scope:** static source inspection and test-contract inspection only. No production code, strategy, V60, V67, baseline, or `main` changes.  
**Decision:** reuse existing systems through a narrow adapter only after source/time semantics are reconciled. Do not create a parallel perception engine.

---

## 1. Executive decision

The repository already contains the major intellectual and causal building blocks. The next engineering task is not another ICT detector. It is a **source-to-fact-to-witness-to-context adapter contract** that preserves the semantics of the existing foundations.

The audit found three distinct systems which must not be treated as interchangeable:

1. **HALAL SPOT backtest stack** under `بوت الاستثمار/`: Binance spot OHLCV research, 5-minute multi-asset data, causal resampling and strategy execution.
2. **Trading Intelligence / MUF stack** under `project/trading_project/`: typed source provenance, Binance Spot 1-minute source adapters, canonical information time, immutable factual price-path records, detector witnesses, candidate waves, factual state graph, and research governance.
3. **ICT reading engine** under `project/trading_project/src/trading_system/ict_engine/`: a bounded EURUSD 5-minute BID/ASK/spread candle engine with swing, liquidity, FVG, HTF, sessions, waiting, and narrative components.

**They are not one runtime.** The Trading Intelligence package has its own `pyproject.toml` and `src/` package layout. The ICT engine imports its own `.data.Candle` and does not expose a HALAL SPOT Binance OHLCV adapter. No direct HALAL SPOT → ICT/MUF integration was found in the inspected entry points.

### Immediate gate

- Reuse the **canonical InformationKey**; never create a second causal clock.
- Reuse MUF S1 factual price path and S2 witness adapter where their source and policy contracts are satisfied.
- Reuse S5/S6 only with their required dataset-role, policy-artifact, identity, and development-governance inputs.
- Do not use the ICT engine's EURUSD loader as a crypto Spot loader.
- Do not map its M5-only liquidity labels directly into multi-timeframe HALAL facts.
- Resolve the documentation status conflict in Section 8 before citing a single certified project-wide test count.

---

## 2. Repository and package boundaries

### 2.1 HALAL SPOT

Relevant inspected files:

- `بوت الاستثمار/engine/causal_primitives.py`
- `بوت الاستثمار/tests/test_zero_lookahead.py`
- `بوت الاستثمار/fetch_binance_5m.py`
- `بوت الاستثمار/strategy_v36_ict_champion.py`

The causal primitives expose:

- `load_asset_ohlcv(data_dir, include_stems=None)`
- `resample_causal_tf(df_1m, freq)`
- `detect_swings_causal(highs, lows, end_times, k)`
- `causal_atr14(highs, lows, closes, period=14)`
- `build_causal_htf_structure(df_1m, freq, swing_k=2)`
- `build_causal_swing_events(df_1m, freq="1h", k=2)`

The module documents completed-timeframe bars with end-time labels and pivot confirmation at `pivot_idx + k`. The HALAL Spot fetcher documents Binance monthly Spot 5m archives, eight crypto pairs, bar-open timestamps converted to UTC text, and a header-normalized OHLCV file layout.

**Known ingestion risk — confirmed in code:** `load_asset_ohlcv` concatenates files, sorts timestamps, silently drops duplicate timestamps using `keep="first"`, and assigns zero to Volume when the column is absent. It casts OHLCV to float but does not, in this function, establish a complete source identity, reject every malformed OHLC envelope, or account for dropped duplicate rows. This is a HALAL data-integrity issue to address additively; do not silently change the historical loader or datasets during this audit.

The HALAL zero-lookahead tests in `بوت الاستثمار/tests/test_zero_lookahead.py` compare causal resampling prefixes and full-backtest prefixes (closed trades, open-position setup, and equity). They establish the tested path's invariance, not correctness of every ICT interpretation or profitability.

### 2.2 Trading Intelligence / MUF

Package root: `project/trading_project/`

- `pyproject.toml` declares a separately installable package, `causal-trading-system`, with `src/` package discovery and pytest rooted at `tests/`.
- The canonical source package is `trading_system.sources`.
- The canonical clock is `trading_system.research.information_time`.
- MUF S0–S15 are under `trading_system.market_understanding`.
- Research/contextual selection is under `trading_system.research.contextual_selection`.
- The ICT recommendation lifecycle is under `trading_system.recommendation`.

This package boundary is real: no import path or dependency declaration was identified that makes HALAL SPOT's `بوت الاستثمار/engine` and the separate `project/trading_project/src` one supported runtime. Do not solve this by copying modules or adding the entire research tree to HALAL imports.

### 2.3 ICT reading engine

Package: `trading_system.ict_engine`

The package `__init__.py` exports only its bounded candle loader/data types and prefix-invariance helper. Individual recognizers are separate modules:

- `swings.py`
- `liquidity.py`
- `gaps.py`
- `displacement.py`
- `htf.py`
- `sessions.py`
- `order_blocks.py`
- `waiting.py`
- `predictions.py`
- `management.py`
- `narrator.py`

Its dedicated tests are in `trading_system/ict_engine/tests/`. The test inventory includes causal, data, swings, liquidity, gaps, HTF, order blocks, sessions, waiting/management, timestamp evidence, real data, and zero-volume cases.

---

## 3. Canonical causal clock — contract crosswalk

### 3.1 Authority

Canonical implementation:

- `project/trading_project/src/trading_system/research/information_time.py`
- `InformationKey`
- `InformationPhase`
- `PositionalTimelineAdapter`
- `TimeIndexedTimelineAdapter`

The key carries:

- `information_key_version`
- `timeline_id`
- `bar_position`
- optional `event_time_utc`
- `information_phase`
- `deterministic_sequence`

The phase order is:

1. `BAR_PRE_CLOSE`
2. `COMPLETED_ROW_AVAILABLE`
3. `RESEARCH_SNAPSHOT_AVAILABLE`

The ordering contract is logical causal serialization, not measured feed/runtime latency. Comparisons across different `timeline_id` values are rejected. Conflicting timestamp provenance at one causal coordinate is rejected. The TimeIndexed adapter requires a timezone-aware, unique, monotonic DatetimeIndex and validates the timestamp against the row position.

### 3.2 MUF S0 availability

- `market_understanding/availability.py`
- `InformationKeyBinding`
- `require_visible_at(fact_key, at_key)`
- `InformationBatchKey`
- `SourceBatchIdentity`
- `MarketChronologyProof.NOT_PROVEN`

S0 wraps the canonical key; it does not redefine it. It rejects cross-timeline references, rejects completed-bar facts at the same bar's pre-close phase, preserves UNKNOWN batch identity separately from KNOWN SAME BATCH, and never treats deterministic sequence or append order as market chronology. The tie-order contract remains `NOT_PROVEN`.

### 3.3 HALAL mapping decision

HALAL causal primitives currently express timing through DataFrame timestamps, bar indices, and fields such as `candle_idx`, `confirm_idx`, `confirm_time`, and end-time-indexed resampled bars. These are useful causal facts, but they are **not yet InformationKey records**.

The eventual adapter must:

1. use a declared UTC time-indexed source axis when source timestamps are authoritative; never fabricate timestamps for positional-only inputs;
2. assign `COMPLETED_ROW_AVAILABLE` only when the source bar is complete and decision-available;
3. retain the source bar's origin time separately from its confirmation/availability time;
4. retain the source/dataset identity and bar interval;
5. preserve same-batch ambiguity; do not order two events sharing an information batch by arbitrary sequence;
6. reject duplicate/non-monotonic source timestamps before constructing keys;
7. never infer intrabar high/low ordering from OHLC;
8. never compare keys from separate timelines directly.

**Important MTF issue:** a 4H bar and a 5m bar may become available at the same wall-clock instant. They must be represented as co-visible at the same decision boundary, not artificially ordered because one was serialized first. A common per-instrument decision timeline or an explicit causal join contract is required before MTF comparisons are implemented. Cross-symbol SMT also requires an explicit shared-time/join policy; direct cross-timeline InformationKey comparison is forbidden.

### 3.4 Causal crosswalk status

| Requirement | Existing authority | HALAL state | Decision |
|---|---|---|---|
| Origin vs availability | InformationKey + MUF S0 | Partial equivalents exist in swing confirmation | Adapter required |
| Completed-bar availability | InformationPhase | End-time conventions exist | Formal mapping required |
| Cross-timeline rejection | InformationKey/S0 | Not represented by a single shared contract in HALAL primitives | Must preserve |
| Same-batch tie ambiguity | S0 / TIE_ORDER_CONTRACT | Not established by OHLC | Must remain NOT_PROVEN |
| Prefix invariance | HALAL tests + ICT causal helper + MUF module verifiers | Separate test families exist | Cross-stack equivalence not tested |
| Immutable factual records | MUF S0/S1 | HALAL DataFrames/dicts are not these records | Use typed adapter, no wholesale rewrite |

---

## 4. Source and data-lineage crosswalk

### 4.1 Binance Spot source adapter already present

Files:

- `trading_system/sources/__init__.py`
- `trading_system/sources/binance_spot_kline_ohlc_source.py`
- `trading_system/sources/binance_spot_minute_facts_source.py`

Public functions inspected:

- `load_binance_spot_klines(csv_path, identity=..., expected=..., retrieval_metadata=..., require_full_coverage=True)`
- `cross_witness_sources(klines, facts, ...)`
- `assemble_canonical_bundle(kline_source, minute_facts=None, cross_witness=None)`

The source contract is explicitly **Binance Spot 1m**, microsecond timestamps, canonical CLOSE_TIME index, and a published-kline OHLC semantic label. The companion aggTrades-derived source is executed/initiated-flow evidence, not a replacement for canonical OHLC. Cross-witness comparisons are exact for compatible fields; ambiguous open/close reconstruction is not promoted to canonical OHLC. `TIE_ORDER_CONTRACT = NOT_PROVEN`.

**HALAL compatibility:** the presence of this adapter is highly valuable, but it is not a drop-in validator for the current HALAL 5m gzip files. The current HALAL fetcher normalizes monthly 5m archives to a six-column `Datetime, Open, High, Low, Close, Volume` CSV.GZ representation; the Trading Intelligence adapter expects the documented 12-column 1m kline artifact and explicit `SourceArtifactIdentity`. Their interval, schema, timestamp-unit, and provenance contracts differ.

Do not claim the current HALAL historical 5m dataset has passed the Trading Intelligence Binance source certification unless it is re-ingested or independently attested under the correct source contract.

### 4.2 ICT engine input is not a Spot crypto source

File: `trading_system/ict_engine/data.py`

Its `Candle` is a complete five-minute **EURUSD BID/ASK** candle with bid/ask OHLC, bid/ask volume, and spread fields. The parser is pinned to source years 2022 and 2023 and a 2025-05-01 cutoff. It requires explicit timezone timestamps, 5-minute alignment, strictly increasing timestamps, and valid bid/ask OHLC envelopes. The candle label is bar START; `Candle.end = start + 5 minutes` is its earliest decision time.

This is a strong example of a strict source contract, but it is not HALAL Spot BTC/ETH/SOL input. Reusing its candle type would force fake BID/ASK/spread semantics or lose HALAL's source semantics. **Do not use this loader for crypto Spot.**

### 4.3 Data-integrity issues to preserve as explicit findings

- HALAL loader sorts and drops duplicate timestamps instead of rejecting/accounting for them.
- HALAL loader maps missing Volume to 0, which can collapse “not supplied” into a factual zero.
- HALAL fetcher converts Binance bar-open timestamps into UTC text without embedding a per-file source identity object in the OHLC rows themselves; its separate manifest/GAPS artifacts are important provenance evidence.
- ICT engine has explicit MARKET / NO_MARKET_WEEKEND_FILLER / NO_MARKET_INTRAWEEK_FLAT / UNRESOLVED_ZERO_VOLUME states. These are derived under its pinned EURUSD source assumptions and must not be transferred to crypto without evidence.
- MUF Binance source uses a 1m Spot source contract and CLOSE_TIME semantics; HALAL current data are 5m files and the loader's index begins from the normalized bar timestamp. Any conversion must state whether that timestamp means bar-open or bar-close and convert only using the documented interval contract.

No source data was modified or cleaned in this audit.

---

## 5. Detector reality audit — existing ICT engine

### 5.1 Swings

File: `ict_engine/swings.py`

- API: `swing_trace(candles, basis=PriceBasis.BID)`
- Definition ID: `ENGINEERING_HYPOTHESIS_IMMEDIATE_MARKET_NEIGHBOURS`
- It confirms the middle of three consecutive MARKET candles at the third candle.
- Strict comparisons mean equal highs/lows do not receive an invented tie-break.
- Filler/unresolved zero-volume rows are excluded from market neighborhoods.
- Output distinguishes `source_time` from `confirmed_at`.
- Qualification remains `CANDIDATE_HIERARCHY_WAITING`.

**Classification:** IMPLEMENTED / PREFIX-TESTED in its own ICT candle domain; the test suite includes confirmation timing, equal-extreme tie rejection, filler behavior, BID/ASK separation, and prefix invariance. It is explicitly an engineering hypothesis, not a universal ICT swing hierarchy. It is not the same definition as HALAL's configurable `detect_swings_causal(..., k)`.

### 5.2 Liquidity

File: `ict_engine/liquidity.py`

- API: `liquidity_trace(candles, basis=...)`
- Pool types: `OLD_EXTREME`, `RELATIVE_EQUAL_PAIR`, `HIGHER_TIMEFRAME_EXTREME`.
- Lifecycle: `FORMED`, `TAKEN`, `RETURNED_INSIDE`.
- The current trace constructs old-extreme pools from confirmed swing events and pairs a new swing with the nearest prior swing of the same side.
- Relative equality is represented by a ratio normalized by the intervening opposite swing amplitude; no hard equality cutoff is used.
- Pair definition ID: `ENGINEERING_HYPOTHESIS_NEAREST_PRIOR_RELATIVE_EQUAL_PAIR`.
- The emitted pool currently labels `timeframe="M5"`.

**Classification:** IMPLEMENTED / own-domain causal trace. The relative-equal-pair pairing is an engineering hypothesis. A pool being taken is a price-level event, not proof of resting orders, institutional intent, or a valid reversal. Its M5 label is not a generic timeframe field for HALAL multi-timeframe use.

### 5.3 Fair Value Gaps

File: `ict_engine/gaps.py`

- API: `fvg_trace(candles, basis=...)`
- Definition ID: `ENGINEERING_HYPOTHESIS_THREE_MARKET_CANDLES`
- Emits `CREATED`, `FIRST_TOUCH`, and `FULLY_CLOSED` events.
- The implementation uses three consecutive MARKET candles and preserves the gap lifecycle.
- Full closure is an observable event, not an automatic doctrine-level invalidation.
- Inversion and breakaway subtypes remain explicitly waiting/unresolved in the companion waiting layer.

**Classification:** IMPLEMENTED / own-domain tests exist. The three-market-candle geometry is source-tagged as an engineering hypothesis; it must not be attributed as a universally canonical ICT definition without the matching source dossier.

### 5.4 HTF, sessions, order blocks, displacement

The modules exist and have dedicated tests, but their inputs and calendar assumptions are tied to the ICT engine's Candle/source domain. `htf.py` explicitly aggregates daily/weekly/monthly bars with UTC or New York calendar anchors. These are useful reference implementations, not yet certified HALAL adapters.

**Rule:** do not import a detector result as an authoritative MUF fact. Where appropriate, adapt it as a candidate/witness with source claim IDs, origin key, availability key, detector policy fingerprint, and explicit definition identity.

---

## 6. MUF composition path — reuse before replacement

### 6.1 S1 factual price path

File: `market_understanding/price_path.py`

- `PublishedOhlcBarFact` carries OHLC, `availability_key`, `source_identity`, `dataset_identity`, `published_bar_record_ref`, and optional information-batch identity.
- `CausalObservationStream.accept(fact)` validates source identity, dataset identity, timeline/axis continuity, and strict causal key ordering.
- S1 is factual price-path representation, not a swing/wave/ICT interpretation.
- Its contract explicitly refuses to reconstruct the tick path from OHLC and preserves intrabar chronology ambiguity.

**Recommended role:** canonical factual OHLC layer after the source adapter is proven compatible.

### 6.2 S2 detector witness adapter

File: `market_understanding/detector_witness.py`

- `adapt_detector_witness_stream(bars, confirmation_policy=None, custom_policy_parameters=None, policy_caller_note="", detector_instance=None)`
- It adapts the existing CLOSED Module 2.1A causal swing detector output into immutable witness records.
- Output authority is `WITNESS_ONLY_NOT_MUF_AUTHORITATIVE`.
- Candidate origin and confirmation/availability are separate.
- With no confirmation policy, it runs evidence-only mode; it does not create a configured binary swing policy.
- `verify_prefix_witness_invariance(...)` checks causal prefix projection.

**Recommended role:** use S2 to record detector observations without laundering them into authoritative turning points. Do not write a second generic witness registry.

### 6.3 S5 candidate wave representation

File: `market_understanding/wave_representation.py`

- `construct_candidate_wave_representation(...)`
- `query_wave_representation_as_of(...)`
- `verify_wave_prefix_invariance(...)`
- `evaluate_g1_structural_qualification(...)`

S5 requires a witness bundle, representation spec, explicit policy artifact, dataset identity, and development dataset role. It is not a free-form wave detector and it rejects unauthorized/final-evaluation use. G1 is structural eligibility, not predictive-winner selection.

**Recommended role:** only after the adapter can supply the exact public contracts and after policy governance is configured through the approved modules. No arbitrary pivot policy or new swing scale should be invented.

### 6.4 S6 factual state graph

File: `market_understanding/state_graph.py`

- `create_standard_wave_descriptor_registry()`
- `build_generic_factual_state_graph(...)`
- `query_state_graph_as_of(...)`

S6 builds factual causal state from the S5 candidate-wave bundle and declared descriptor/state-catalog/graph specs. It is not a PnL or signal graph. It should be reused as the structural/context representation layer once S5's prerequisites are satisfied.

### 6.5 Contextual analysis and decision

Files:

- `research/contextual_selection/analysis_lifecycle.py`
- `research/contextual_selection/decision_layer.py`

- `AnalysisEngine.analyze(as_of)` creates an as-of analytical record with observations, structural facts, interpretations, conditional forecasts, and the next awaited observation.
- `decide(record=..., model=..., ...)` emits a contextual decision with opposing evidence and a discriminating next event.
- The module explicitly describes `selection_quality = NOT_ESTABLISHED`; the decision ranking is provisional and must not be treated as a trading edge.
- This analysis engine is bounded to one instrument and its own frame/policy setup; MTF/asset integration still needs a validated data and identity contract.

**Recommended role:** use its evidence/interpretation/forecast lifecycle as an analytical reference, not as a buy/sell signal or a profitability claim.

### 6.6 Causal ICT trade lifecycle

File: `recommendation/causal_ict_lifecycle.py`

The module consumes canonical `InformationKey` records and explicit caller-owned risk/qualification contracts. It includes long and short direction constants and an explicit recommendation/trade lifecycle. It is therefore not automatically HALAL Spot compliant: the HALAL adapter must enforce long-only, cash-only, one-slot/cash limits, real spot fees/slippage, and the correct execution semantics before any call into this layer. Its software closure/mutation tests are not profitability or live-execution certification.

---

## 7. Proposed integration architecture — adapter only, no duplicated engine

This is a design proposal, not implemented code.

```text
HALAL Spot raw Binance artifacts
    |
    v
Source/Integrity Gate
    - source artifact identity
    - interval and timestamp convention
    - OHLCV validation
    - duplicate/missing/zero-volume accounting
    - anomaly quarantine, never silent repair
    |
    v
Canonical Binance Spot source adapter (reuse where exact schema fits)
    |
    v
Shared per-instrument decision-time axis
    - UTC
    - completed-bar availability
    - same-batch ambiguity retained
    |
    v
Canonical InformationKey + MUF S0 availability
    |
    v
MUF S1 PublishedOhlcBarFact / CausalObservationStream
    |
    v
Existing detector(s) -> S2 witness-only records
    |
    v
S5 candidate wave representation
    |
    v
S6 factual state graph / descriptor registry
    |
    v
Existing ICT liquidity / FVG / OB / HTF components
    adapted only when source claims, policy and causal keys are preserved
    |
    v
Contextual analysis lifecycle + decision layer
    |
    v
HALAL Spot suitability / long-only / cash-only qualification gate
    |
    v
Causal recommendation lifecycle (only after suitability proof)
    |
    v
Separate execution/backtest adapter and independent validation
```

### Adapter rules

- One authoritative source identity per input artifact; no generic symbol-less OHLC rows.
- One canonical InformationKey authority; no local timestamp comparator.
- A single shared decision-time axis per instrument is required for lawful MTF as-of joins. Cross-symbol SMT requires an explicit common-time join, not direct cross-timeline comparison.
- Keep factual bars, detector candidates/witnesses, derived structure, interpretation, forecast, and trade recommendation as distinct record types.
- Preserve all missing/ambiguous/unavailable states; never coerce them to zero/false.
- Do not label a proxy as actual volume/order flow.
- Do not call a liquidity level a resting-order book.
- Do not treat a wick/close sequence inside one OHLC bar as known chronology.
- Keep the current HALAL backtest and V60 baseline frozen during adapter design.

---

## 8. Governance and validation discrepancy — blocking documentation issue

The checked-in project status artifacts disagree:

| Artifact | Stated status / validation |
|---|---|
| `project/trading_project/README.md` | Says current through Module 6.2B-1 V1.1 and reports 701 collected / 701 passed |
| `project/trading_project/SNAPSHOT_STATUS.md` | Says authoritative closed milestone is 6.2A-4 V1 Stage 1 and 701 / 701 |
| `project/trading_project/PROJECT_HANDOFF_MAP.md` | Says 6.2A-4 Stage 1, says 6.2B-2 NOT AUTHORIZED / NOT STARTED, and lists an older next-module boundary |
| `project/trading_project/docs/STATUS.md` | Lists 6.2A-4 through Stage 4C-1, 6.2B-1, MUF S0–S15, and Module 7.0 as CLOSED |
| `project/trading_project/docs/FINAL_VALIDATION.md` | Reports 1,072 collected / 1,072 passed and lists Stage 4C-1, 6.2B-1, MUF, and source-adapter closures |

This is not a cosmetic issue. A future integration must know which release contracts and test baselines are authoritative. The source code may contain later closed modules while handoff/snapshot docs still describe an earlier checkpoint.

**No test suite was executed in this audit.** The pass counts above are transcribed from repository documents, not independently rerun or verified here. Do not state “the current full suite passes” based only on these docs.

**Required resolution:** reconcile README, SNAPSHOT_STATUS, PROJECT_HANDOFF_MAP, STATUS, FINAL_VALIDATION, release records, and `MANIFEST.sha256` against one exact commit. Do not rewrite a CLOSED module or regenerate its manifest as part of this read-only audit.

---

## 9. Readiness classification from inspected evidence

| Component | Source verified | Implemented | Causal tests | Real data | Adversarial | Generalization | Edge |
|---|---|---|---|---|---|---|---|
| HALAL causal primitives | Source behavior inspected | Yes | Dedicated prefix tests documented | HALAL historical data path present | Partial; inspect test cases per primitive | Not established here | Not established |
| InformationKey / S0 | Contract and tests inspected | Yes | Dedicated tests present | Not an edge claim | Dedicated attacks/tests present | Not established here | N/A |
| ICT swings/liquidity/FVG | Claim IDs and definition IDs present | Yes | Dedicated prefix/behavior tests present | ICT engine real-data tests exist; dataset is pinned EURUSD | Some explicit tie/filler cases | Not established for crypto Spot | Not established |
| MUF S1/S2/S5/S6 | Module contracts inspected | Yes | Dedicated test files present | Source-specific, not HALAL cross-stack | Module tests exist; not rerun here | Not established for HALAL multi-asset | Not established |
| Contextual selection | Source/design and tests present | Yes | Dedicated tests present | Research pipeline, not HALAL edge | Regression/integration tests present | Ranking quality explicitly NOT_ESTABLISHED | Not established |
| Causal ICT lifecycle | Module + closure artifacts referenced | Yes | Dedicated 20/20 and mutation report recorded in prior closure artifact | No HALAL Spot execution certification | 8/8 mutation result reported in closure artifact | Not established for HALAL Spot | Not established |

The table deliberately does not promote a module from “tests exist” to “tests rerun,” from “real data” to “generalizes,” or from “software closed” to “profitable.”

---

## 10. Next work order

The next safe increment is **not detector implementation**. It is a controlled adapter specification and data-integrity test plan, in this order:

1. Pin the exact HALAL Spot dataset inventory and source metadata per symbol/interval/file, including file hashes, open/close timestamp meaning, missing bars, duplicates, zero-volume rows, and anomalous candles.
2. Reconcile the project documentation/status conflict against release manifests and one exact HEAD.
3. Define a versioned HALAL source artifact identity and validate existing 5m files without mutating them.
4. Define the shared per-instrument decision-time axis and exact InformationKey mapping, including 5m/1h/4h simultaneous closes and source-batch identity.
5. Prove the adapter with adversarial cases: duplicate timestamps, gaps, partial bars, timestamp shifts, same-time HTF/LTF availability, missing volume, zero-volume ambiguity, and future append/truncation.
6. Only then feed canonical facts into MUF S1 and existing detector outputs into S2 witness records.
7. Reuse S5/S6 only after their explicit policy/dataset-governance inputs are legitimately available.
8. Run independent held-out multi-asset and multi-regime tests before any edge claim or recommendation integration.

### Decision rule

Reuse a component unchanged when its declared contract matches. Extend it additively when it partially matches. Reject the proposed reuse when a reproducible counterexample shows a semantic mismatch. Never replace an existing engine just because an adapter is inconvenient.

---

## 11. Inspected source identities (SHA-1 Git blob IDs)

The following blob IDs pin the exact files inspected on the audited branch:

- `information_time.py`: `f5b1583487d48a0513988261b3c70e7554e56204`
- `availability.py`: `87512538658f4efa8856bcec16553df88d53d3ef`
- `contracts.py`: `2e6b7f67c1302319acae83fe038a8271c881a3a0`
- `records.py`: `1ddf6395b9f182da0a986f210ab28ed0130e8ec5`
- HALAL `causal_primitives.py`: `ff21967709a999bb8e6c6af24edc3ed6ef6b698c`
- HALAL `test_zero_lookahead.py`: `509ac24c25bc5f3632c4c988f6119e1821f56b72`
- ICT `data.py`: `378dd705517fa1c94b301cb7c86e14e8d11d2c55`
- ICT `causal.py`: `8a122c92716f398816947074b794a0aa8738b729`
- ICT `swings.py`: `c06edc972927bf53a97941010a0f25891afcae3f`
- ICT `liquidity.py`: `a889d7a2da55f789183bfad7b655db1ff74fe801`
- ICT `gaps.py`: `9ef3efbecd1aaffad8844e04a1667bdb382babdb`
- MUF `price_path.py`: `d2690ae2ef0b887e9a4b206332997ca33b9cd5cc`
- MUF `detector_witness.py`: `b10fe9db093af2fb423a9da58d3f4e4f1037b789`
- MUF `wave_representation.py`: `dd739acfd22f311cd4cab48c43c11218215b0120`
- MUF `state_graph.py`: `ef1b8cd7ec692f3cc387c3fb90b3ba4fa4ba9939`
- Context `analysis_lifecycle.py`: `f01faee480081fb5d40a11c918cc1893cc7559f8`
- Context `decision_layer.py`: `1d8b4b72040a7484b0d1ca39b66e5f4fe84f714a`
- Binance source `binance_spot_kline_ohlc_source.py`: `f4d52f74d1c81e272831f27d6a05585e29166d91`
- ICT recommendation `causal_ict_lifecycle.py`: `976cbfa4da64159fa824881b47671c3e42b9f5c2`

**Audit conclusion:** the repository already contains the building blocks for a sophisticated causal market-understanding system. The unproven part is the bridge between the HALAL Spot 5m dataset/engine and the canonical MUF/ICT contracts. That bridge—not another detector—is the next engineering target.


---

## 12. HALAL Spot dataset inventory — repository metadata audit

This section was added after inspecting the actual GitHub directory listings and the strategy runner's data path. It is a metadata inventory, not a validation of compressed candle contents.

### 12.1 Tracked data layout observed

Under `بوت الاستثمار/data/` the repository exposes:

- `BTCUSD_5m/`: eight yearly gzip files, `2019.csv.gz` through `2026.csv.gz`.
- `binance_5m/`: eight symbol directories:
  - `ADAUSDT_5m`
  - `AVAXUSDT_5m`
  - `BNBUSDT_5m`
  - `BTCUSDT_5m`
  - `ETHUSDT_5m`
  - `LINKUSDT_5m`
  - `SOLUSDT_5m`
  - `XRPUSDT_5m`

Each of the eight Binance symbol directories contains **47 monthly gzip files**, from `2023-01.csv.gz` through `2026-11.csv.gz`, for **376 tracked monthly files total**. This confirms the expected 8 × 47 directory/file inventory from GitHub metadata.

The directory listing of `binance_5m/` contains the eight symbol directories but does **not** contain the fetcher's expected root-level `MANIFEST.sha256` or `GAPS.json`. The fetcher code says it writes these files locally. Their absence from the tracked directory means this repository snapshot does not provide the generated per-file hash/row-count and gap ledger alongside the 376 compressed files.

**Not verified:** actual rows inside the gzip archives, per-month row counts, timestamp continuity, duplicate rows, OHLC validity, missing intervals, or the reported LINK anomaly. GitHub metadata inspection alone cannot prove these.

### 12.2 Runner path and basket selection

In `strategy_v36_ict_champion.py`:

- `run_backtest(...)` begins at line 5170.
- It imports `load_asset_ohlcv` and `resample_causal_tf` around lines 5197–5198.
- It calls `discover_symbols(data_dir)`, then loads each selected symbol directory using `load_asset_ohlcv(data_dir / sym, ...)` around line 5219.
- It constructs 5m, 15m, 30m, 1h, and configured structural-timeframe frames around lines 5222–5226.
- `discover_symbols` is defined around line 4963 and scans immediate child directories matching the crypto prefix whitelist, then applies `MAX_COINS`.
- `V32_DATA_DIR` is declared empty by default with a comment that empty means the legacy `DATA_DIR`; the same comment says the Binance basket requires pointing the lab at `data/binance_5m`.

This means the presence of the eight-symbol basket in the repository does not by itself prove that a given backtest run used it. The effective `data_dir`, selected symbol list, and run configuration must be captured in each run artifact. A run using the legacy root and a run explicitly pointed at `data/binance_5m` are different experiments.

### 12.3 Confirmed resampling contract mismatch

The HALAL `resample_causal_tf` docstring says its input is 1-minute OHLC and its positional provenance columns are named `first_1m_pos` and `last_1m_pos`. However, the inspected v36 runner loads the HALAL 5-minute source files and passes that DataFrame directly to the same function for all requested frames, including `5min`, `15min`, `30min`, `1h`, and `STRUCT_TF`.

Consequences:

1. The positional columns named `first_1m_pos` / `last_1m_pos` actually index rows of the supplied 5-minute DataFrame in this runner path. Their names and documented meaning do not match their actual coordinate domain.
2. The aggregation uses OHLC first/max/min/last and drops empty bins, but it does not verify that every expected 5-minute constituent exists before emitting a larger completed timeframe bar.
3. Therefore a partially populated 15m/1h/4h bin can be emitted and labeled at its scheduled end time. This is not automatically a future-data leak, but it is a **bar-completeness / factual-state correctness risk**: a partial high-timeframe aggregate can be mistaken for a fully observed completed bar.
4. A missing 5-minute candle can also change which observations are treated as consecutive source rows. That matters for swing windows, displacement geometry, and HTF structure.

This is a code-level contract mismatch established by the inspected runner and primitive. It does not establish how often incomplete bins occur in the actual datasets; that requires a raw-data audit.

**Do not hot-patch the existing primitive in place during this audit.** First create a separately versioned data-integrity check and adversarial tests against synthetic complete, partial, gapped, duplicated, and boundary-truncated bins. The check must report the exact missing constituents and must not invent or forward-fill candles.

### 12.4 Next data audit required

Before a HALAL-to-MUF adapter is approved, create a read-only audit output for all 376 Binance monthly files that records:

- symbol, interval, month, Git blob identity, compressed byte size, and source URL/contract;
- decompressed row count and exact column schema;
- timestamp unit and whether each row timestamp is bar-open or bar-close;
- first/last timestamps and expected calendar coverage;
- duplicate timestamps, non-monotonic rows, missing 5-minute slots, and partial first/last months;
- invalid OHLC envelopes, non-finite values, negative volume, zero-volume semantics, and exact repeated/filler rows;
- expected constituent count for each derived 15m/30m/1h/4h bar;
- anomaly records (including known extreme values) without silently deleting or repairing them;
- reproducible source/file hashes and a manifest that is committed alongside the audit report, not substituted for the raw source files.

The output must separate `OBSERVED`, `DERIVED`, `UNAVAILABLE`, and `NOT_CHECKED`. It must not convert “not checked” into “clean”.

### 12.5 Data-audit gate

Until this audit is complete:

- the 376-file count is verified, but content integrity is not;
- the 5m source-to-HTF completeness contract is not verified;
- the current source data cannot yet be declared equivalent to the Trading Intelligence Binance 1m source adapter;
- no cross-stack causal adapter should be promoted to production;
- no strategy performance result should be invalidated solely by this finding, but its source-bar completeness assumptions need explicit qualification.


### 12.6 Existing 1m-to-5m builder — reuse boundary and additional findings

A further inspection found an existing utility:

- `بوت الاستثمار/build_5m_from_1m.py`
- `read_1m(src, sym, month)`
- `to_5m(df1)`
- `validate(sym, month, built)`

This means we should **not create another 1m-to-5m builder**.

What it already does:

- reads mirrored Binance Spot 1m monthly data;
- aggregates OHLCV into 5m bars;
- counts the number of 1m constituents in `_n`;
- reports `partial_5m_bars` in `BUILD_5M_REPORT.json`;
- can compare built 5m bars against held official `*.csv.gz.ref` archives when such references exist.

However, the current behavior has important limits:

1. `read_1m` sorts rows and silently drops duplicate timestamps before aggregation.
2. `to_5m` computes `_n`, but drops only rows with missing OHLC. It does **not** reject or exclude `_n < 5`; partial 5m bars remain in the output.
3. `main` counts and prints partial bars, but still writes them into the target monthly archive.
4. The builder does not prove that every expected 1m timestamp exists inside each month before aggregation.
5. `validate` returns `reference=None` when the official reference file is absent. In that case no bar-by-bar source equivalence has been established.
6. The repository's currently listed `BTCUSDT_5m` monthly directory contains only the `.csv.gz` files; no `.csv.gz.ref` comparison artifacts were listed there.
7. No `BUILD_5M_REPORT.json` was present in the listed `binance_5m/` root.

The direct 5m fetcher also exists and is the correct reuse point for direct official 5m archive acquisition. Its `MIN_ROWS` test is a monthly row-count floor, not an internal timestamp-continuity test. Its final “no gaps” message means no coin-month file was missing or below its row-count floor; it does not prove that every 5m interval inside every month is present.

### 12.7 Revised implementation decision

The data-quality gap is now more precise:

- Do not build a new downloader.
- Do not build a second 1m-to-5m aggregator.
- Do not duplicate the existing manifest/gap-report writers.
- Extend the existing data audit path with strict, separately reported validation and tests:
  - preserve and report duplicate rows before any sort/drop;
  - verify the complete expected 1m grid before treating a 5m aggregate as complete;
  - fail or mark partial aggregates explicitly rather than quietly using them as completed bars;
  - make the chosen behavior for partial first/last bins explicit;
  - distinguish “monthly file exists” from “all expected intramonth intervals exist”;
  - require a real official reference artifact before claiming source-equivalence validation;
  - preserve current raw files and historical reports unchanged.

The first code change, if later authorized by the audit evidence, should be an additive strict validation mode or a separate audit command that reuses the current parsing/aggregation functions. It must not alter the default historical pipeline until a before/after equivalence test proves the intended scope.


---

## 13. Executed Binance Spot 5m integrity audit — first full-data evidence

**Workflow:** `audit-halal-spot-data`  
**Run:** `48271073550`  
**Audited code/test commit:** `64d8043d18cde6e87c8f9030ee6be5f3f0e48b20`  
**Result artifact:** [halal-spot-data-integrity](https://github.com/jfjdjdieifne/TRADING-BOT/actions/runs/48271073550/artifacts/16266742816)  
**Workflow log:** https://github.com/jfjdjdieifne/TRADING-BOT/actions/runs/48271073550

### 13.1 Execution evidence

- The dedicated synthetic test suite ran **9 tests; 9 passed**.
- The read-only audit opened all **376/376** tracked monthly gzip archives: 8 symbols × 47 months.
- It parsed **3,273,856** rows.
- It emitted a JSON report, a per-file SHA-256/Git-blob manifest, and a Markdown summary as a retained GitHub Actions artifact.
- The audit did not modify, sort, repair, deduplicate, fill, or rewrite any source data.
- The full-data job is intentionally non-green because the source inventory contains incomplete coverage. A red audit is not a test-suite failure: the 9 synthetic tests passed, while the real-data gate correctly rejected incomplete source coverage.

### 13.2 Aggregate result

| Classification | Files | Meaning |
|---|---:|---|
| PASS | 360 | Full monthly expected timestamp grid; no detected structural errors |
| FAIL | 8 | March 2023 contains 16 internal absent 5m slots per symbol, overlapping a verified Binance Spot halt |
| PARTIAL | 8 | November 2026 file ends early at 2026-11-21 23:55 UTC |
| Missing expected files | 0 | All 376 symbol-month paths exist |

Aggregate counts:

- Total expected 5m slots: 3,294,720.
- Observed rows: 3,273,856.
- Missing expected slots: 20,864.
- Internal missing slots: 128 = 8 symbols × 16.
- Trailing missing slots: 20,736 = 8 symbols × 2,592.
- Leading missing slots: 0.
- Duplicate timestamps: 0.
- Out-of-order rows: 0.
- Misaligned timestamps: 0.
- Out-of-month timestamps: 0.
- Invalid OHLC envelopes: 0.
- Non-finite OHLCV rows: 0.
- Non-positive OHLC rows: 0.
- Negative-volume rows: 0.
- Zero-volume rows: 112 = 8 symbols × 14; all had no OHLC price movement.
- Consecutive identical OHLCV rows: 104 = 8 symbols × 13.

### 13.3 March 24, 2023 — exchange halt, not an unexplained feed gap

All eight tracked symbols show the same timestamp pattern:

- 14 flat zero-volume 5m rows, from 11:30 through 12:35 UTC inclusive;
- then 16 absent 5m bar-open timestamps, from 12:40 through 13:55 UTC inclusive;
- the expected next bar opens at 14:00 UTC.

For each flat row, `Open = High = Low = Close` and `Volume = 0`. These are not observed price movements.

This aligns with Binance's own record: its official blog says Spot trading was temporarily disabled at 11:27 UTC due to a trailing-stop matching-engine issue and resumed at 14:00 UTC. The official maintenance-complete announcement also specifies the 14:00 UTC Spot resumption and clarifies that the maintenance applied to the Spot system.

Sources:
- https://www.binance.com/en/blog/from-our-ceo/6789340645608890113
- https://www.binance.com/en/support/announcement/detail/813a31506e9f478ea8c1058b425df87a

**Interpretation boundary:** the venue halt is SOURCE-VERIFIED and the alignment with the eight local OHLCV files is REAL-DATA-VERIFIED. OHLC does not reveal the matching-engine state or exact intrabar execution path. Do not infer those.

The affected 4h bin beginning at 12:00 UTC has only 32 observed 5m constituents out of 48. The corresponding 15m, 30m, and 1h bins are also incomplete. The existing resampler can still emit these time-bucket aggregates; it does not attach a venue-maintenance status or constituent-completeness contract.

**Decision:** preserve the raw flat rows and absent timestamps. Do not forward-fill or fabricate 16 bars. Represent the outage as a venue-scoped no-market event and annotate every derived timeframe that overlaps it. This is not a general crypto-market closure and must not be generalized to other venues.

The source-backed event record is now stored at:
`بوت الاستثمار/data/events/binance_spot_maintenance_events.json`.

### 13.4 November 2026 — incomplete trailing month

All eight November files contain 6,048 rows, exactly 21 days of 5m bars, with:

- first bar: `2026-11-01T00:00:00Z`;
- last bar: `2026-11-21T23:55:00Z`;
- trailing coverage absent: 2,592 expected slots per symbol, covering November 22–30;
- no internal missing slots within the observed span.

This is classified PARTIAL, not an internal data-gap failure. The repository does not contain evidence explaining why the November archives stop on the 21st.

**Backtest rule:** do not treat November 2026 as a complete month or include dates after 2026-11-21 23:55 UTC. Reacquire or independently attest the missing tail before extending any test window into it. Do not silently infer that the missing tail is zero activity.

### 13.5 What the audit proves — and does not prove

Proved for the inspected tracked files:

- archive inventory and compressed-file SHA-256/Git-blob identities;
- UTC-aware bar-open timestamp parsing;
- uniqueness, ordering, interval alignment, monthly coverage;
- OHLC envelope and numeric sanity;
- zero-volume and repeated-flat-row evidence;
- exact 15m/30m/1h/4h constituent counts.

Not proved:

- equivalence of every stored row to the official Binance source archive;
- the source history or provenance of each compressed file beyond its tracked Git identity and repository documentation;
- trade-level executions, order-book state, or intrabar price path;
- whether every flat zero-volume bar is generated by the exchange or by an upstream archival process;
- performance impact or strategy profitability.

The audit is a source-integrity and availability check, not a trading-edge test.

---

## 14. Engineering decision after the full-data audit

1. Keep all 376 source archives immutable.
2. Keep the 2023-03-24 event ledger as separate source metadata; do not embed fabricated candles in OHLCV.
3. Preserve 2026-11 as a partial month and constrain historical evaluations to the observed endpoint until a complete archive is verified.
4. Add a narrow source/availability adapter that can distinguish:
   - observed traded bars;
   - observed zero-volume flat bars;
   - absent intervals;
   - verified venue maintenance;
   - partial monthly coverage;
   - unavailable or unknown provenance.
5. Feed those typed states into the existing canonical InformationKey/MUF path. Do not create a second clock or a duplicate market-perception engine.
6. Before promoting an HTF aggregate, carry its observed constituent count and any maintenance overlap. A completed wall-clock bucket is not automatically a fully traded or fully covered bucket.
7. Add adversarial tests for a venue halt with flat zero-volume rows, absent rows, the first post-resumption bar, and an unrelated unexplained internal gap.
8. Only after that adapter contract is proven should the existing MUF S1 factual path and S2 witness layer consume these bars.

**No strategy, V60 baseline, frozen report, or `main` branch was changed by this audit.**


---

## 15. MUF S1 integration blockers found and repaired

### 15.1 DeclaredGrid numeric-position defect

A regression test was added for a 12-position time grid. Before the fix, the S1 test file reported **20 passed, 1 failed**. The failure was reproducible in `DeclaredGrid.__post_init__`:

- the grid required `canonical_origin_order(expected_keys)`;
- `canonical_origin_order` serializes `bar_position` as text for deterministic ordering of unordered semantic sets;
- lexical ordering places position `10` before `2`;
- the grid separately requires strict causal `InformationKey` order, which uses numeric bar positions.

A chronological grid is an ordered timeline, not an unordered tie-set. The incorrect canonical-serialization-order check was removed from `market_understanding/price_path.py`; strict monotonic InformationKey ordering and uniqueness remain enforced. The tie-set serializer itself was not changed.

### 15.2 Bulk InformationKey construction

The first adapter prototype called `TimeIndexedTimelineAdapter.key_for_position` once for every expected 5m slot. That method validates the full DatetimeIndex on each call, which would repeat a full-index validation hundreds of thousands of times.

Added `TimeIndexedTimelineAdapter.keys_for_index`:

- validates the time index once;
- creates the complete ordered key tuple using the same canonical InformationKey fields and phase;
- retains UTC normalization and the same timeline/position semantics;
- avoids creating a second causal clock.

A regression test constructs 12,000 keys and compares representative bulk-generated keys against the existing single-position API.

### 15.3 Implemented HALAL Spot 5m → MUF S1 adapter

New module:
`project/trading_project/src/trading_system/market_understanding/halal_spot_5m_adapter.py`

It reuses:

- canonical `TimeIndexedTimelineAdapter` and `InformationKey`;
- canonical `SchemaIdentity`;
- existing `PublishedOhlcBarFact`;
- existing `DeclaredGrid`;
- existing `CausalObservationStream`.

Adapter contract:

- source row timestamp is UTC Binance 5m BAR-OPEN;
- S1 availability key is BAR-OPEN + 5 minutes at `COMPLETED_ROW_AVAILABLE`;
- a full expected 5m close-time grid is created for the requested continuous month range;
- the timeline identity includes symbol, interval, and first-month origin;
- dataset identity is content-addressed from the ordered monthly archive SHA-256 manifest;
- each fact carries source schema identity, dataset identity, and file-hash/row/time provenance;
- rows are never sorted, deduplicated, repaired, or forward-filled;
- missing slots are explicit and classified as retrospective event alignment, dataset head/tail absence, or unexplained internal gaps;
- volume is retained as sidecar metadata because S1's published OHLC fact is intentionally OHLC-only;
- zero-volume flat rows remain factual source rows with `NO_TRADE_FLAT` activity state;
- zero-volume rows with price movement remain `UNRESOLVED_ZERO_VOLUME_PRICE_MOVEMENT`;
- event labels remain retrospective data-integrity annotations and are not inserted into InformationKey or S1 facts as if the event had been known at that time.

The adapter accepts a continuous ordered list of monthly files for one symbol. It does not yet perform multi-symbol SMT joins, HTF aggregation, detector inference, strategy decisions, or execution.

### 15.4 Test evidence

Workflow `48273186131` completed:

- **46 passed** across the existing S1 price-path tests, canonical information-time tests, and new HALAL Spot adapter tests;
- the real-data audit then ran and retained its separate incomplete-source result.

Test files:

- `project/trading_project/tests/test_muf_s1_price_path.py`
- `project/trading_project/tests/test_research_information_time.py`
- `project/trading_project/tests/test_halal_spot_5m_adapter.py`

The tests cover numeric grid positions beyond 10, bulk keys through position 11,999, bar-open-to-close availability, month-boundary positions, duplicate rejection, timezone-awareness, no-trade classification, retrospective maintenance alignment, unexplained gaps, and sparse S1 ingestion without synthetic bars.

### 15.5 Exact inspected blobs at the integration checkpoint

- `market_understanding/price_path.py`: `c8789e5fee7a54f885291c5c080e376b5b2ba7c8`
- `research/information_time.py`: `04f4835fbb1842ede609e5afd557a3588b21199a`
- `market_understanding/halal_spot_5m_adapter.py`: `d1c1e21b34e4ee4939424254f201401b652009c8`
- `tests/test_muf_s1_price_path.py`: `e18da966956f2d3bc1ec3f98624a948cb09d7735`
- `tests/test_research_information_time.py`: `179e8442e60bb30641062a3779369338fd34be10`
- `tests/test_halal_spot_5m_adapter.py`: `ad807335c03a38f8c34a44c3141f02b1c103bd2d`

**Scope boundary:** this is a source-to-S1 bridge and causal-contract repair. It is not a strategy, does not claim predictive quality, and does not change the HALAL backtest or any frozen baseline.


---

## 16. Real-data adapter validation and final audit run

**Workflow:** [48273544418](https://github.com/jfjdjdieifne/TRADING-BOT/actions/runs/48273544418)  
**Exact tested commit:** `bc0406022cb1b968c9b2d5eff0bb15264f2af18a`  
**Retained full-data artifact:** [halal-spot-data-integrity](https://github.com/jfjdjdieifne/TRADING-BOT/actions/runs/48273544418/artifacts/16268398363)

### 16.1 Software tests

- Synthetic HALAL data-integrity tests: **9 passed**.
- MUF S1, canonical InformationKey, and HALAL Spot adapter tests: **46 passed in 3.43s**.
- The real BTCUSDT adapter validation step completed successfully.

### 16.2 Real BTCUSDT adapter load

The adapter loaded all 47 BTCUSDT monthly files, not a fixture:

| Measure | Observed |
|---|---:|
| Expected 5m close-time grid | 411,840 |
| Published source rows | 409,232 |
| NO_TRADE_FLAT rows | 14 |
| Unresolved zero-volume price-movement rows | 0 |
| Post-hoc event-aligned absent slots | 16 |
| Trailing unavailable slots | 2,592 |
| Positive-volume bars inside the retrospective halt window | 0 |

The adapter classified the March 24 event and November tail as designed. It did not create the 2,608 absent OHLCV rows.

**Not yet done:** a full 409,232-fact BTC S1 stream replay has not been benchmarked. The real-data validation constructed the source observations and declared grid; the S1 stream ingestion test used a sparse synthetic dataset. Full multi-symbol S1 replay remains a separate memory/runtime gate.

### 16.3 Full 376-file integrity run

The same workflow then re-audited all 376 tracked archives and retained the evidence artifact.

- 360 PASS files.
- 8 March 2023 files with the same 16 internal event-aligned missing slots per symbol.
- 8 November 2026 PARTIAL files ending on November 21.
- 3,273,856 observed rows.
- 20,864 missing expected slots: 128 internal event-aligned + 20,736 trailing.
- 0 duplicate timestamps.
- 0 invalid OHLC rows.

The overall data-audit status is **FAIL** because the strict full-month coverage gate is not fully satisfied. This does not mean the 46 software tests failed: they passed. The failure is the intended real-data coverage gate, with the March gap explained by the official Spot maintenance event and the November tail explicitly partial.

The audit output and file-hash manifest are retained in the workflow artifact; no raw archive was changed.


---

## 17. Eight-symbol real-data adapter validation

**Workflow:** [48274092867](https://github.com/jfjdjdieifne/TRADING-BOT/actions/runs/48274092867)  
**Exact tested commit:** `591d400c33ecde2794a7df62bdfa26866c782c1b`  
**Retained artifact:** [halal-spot-data-integrity](https://github.com/jfjdjdieifne/TRADING-BOT/actions/runs/48274092867/artifacts/16268329771)

The MUF adapter successfully loaded and validated every tracked monthly archive for all eight symbols, sequentially (one symbol timeline at a time):

- ADAUSDT
- AVAXUSDT
- BNBUSDT
- BTCUSDT
- ETHUSDT
- LINKUSDT
- SOLUSDT
- XRPUSDT

For each symbol, the real-data assertions passed:

- 47 monthly files;
- 411,840 expected 5m close-time positions;
- 409,232 observed rows;
- 14 flat zero-volume rows;
- 16 post-hoc event-aligned absent slots;
- 2,592 trailing unavailable slots;
- zero unresolved zero-volume price-movement rows;
- zero positive-volume rows conflicting with the retrospective maintenance window;
- coverage classified as event-aligned gaps plus partial month coverage.

The targeted software suite reported **46 passed in 3.62s**. The full 376-file integrity audit again reported 360 PASS, 8 March event-gap files, and 8 partial November files; its overall status remains FAIL because complete monthly coverage is not established. The audit artifact retains the file-hash manifest and detailed per-file evidence.

This proves the source adapter's parsing, identity, timestamp mapping, expected-grid construction, activity classification, and missing-slot classification across all eight real symbol histories. It does not yet prove a full 3.27-million-fact S1 stream replay or any strategy edge.


---

## 18. First real-data S2 witness integration — Module 2.1A evidence-only

**Workflow:** [48275816326](https://github.com/jfjdjdieifne/TRADING-BOT/actions/runs/48275816326)  
**Exact tested commit:** `71207123dcee43a1cf4599ca51de3b06783c02f8`

### 18.1 Why segmentation was required

The existing S2 adapter validates strict InformationKey order, timeline, source, and dataset identity, but its detector receives a sequential DataFrame of highs/lows and does not itself know the source's expected-grid gaps or volume sidecar.

Passing the whole observed row list directly would make rows on either side of a missing interval appear adjacent to Module 2.1A. Passing zero-volume flat rows would also allow non-traded placeholders to participate in the detector's sequential wick-extreme state.

The HALAL adapter now exposes:

- `contiguous_traded_segments()`: splits on every non-TRADED row and every non-consecutive expected-grid position;
- `build_s2_evidence_only_segments()`: runs the existing S2 adapter on each segment with no confirmation policy.

This reuses the existing Module 2.1A detector. No new swing detector, pivot threshold, ATR rule, candle-count threshold, or binary confirmation policy was added.

### 18.2 Real BTCUSDT March 2023 result

The real March archive contained 8,912 published source rows:

- 14 NO_TRADE_FLAT zero-volume rows were preserved in the source/S1 dataset but excluded from S2 traded segments;
- 16 absent 5m slots were retained as POST_HOC_EVENT_ALIGNMENT missing slots;
- the 5m traded observations were split into exactly two contiguous segments:

| Segment | Expected-grid positions | Traded observations |
|---|---:|---:|
| Pre-halt segment | 0–6,761 | 6,762 |
| Post-resumption segment | 6,792–8,927 | 2,136 |
| Total | — | 8,898 |

No segment crosses the zero-volume rows or the missing maintenance interval.

### 18.3 S2 witness result

Both real segments were processed by the existing Causal Adaptive Swing Detector in `EVIDENCE_ONLY_NOT_CONFIGURED` mode:

- candidate witnesses: **8,898**;
- binary swing-event witnesses: **0**;
- binary swing confirmations: **0**;
- every candidate record retained `WITNESS_ONLY_NOT_MUF_AUTHORITATIVE` authority;
- no confirmation policy or MUF authority policy was configured.

Candidate-side observations were:

| Segment | UNDECIDED | LOW candidate | HIGH candidate |
|---|---:|---:|---:|
| Pre-halt | 2 | 6,760 | 0 |
| Post-resumption | 2 | 0 | 2,134 |

**Interpretation limit:** these are the internal states of one alternating wick-extreme candidate tracker. They are not trend labels, HH/HL/LH/LL structure, confirmed swing points, institutional intent, bullish/bearish probabilities, or trade signals. The detector's own source contract explicitly says it does not classify market structure, BOS/CHoCH, liquidity, zones, or trading signals.

### 18.4 Test evidence

The focused MUF workflow completed successfully:

- **48 passed in 2.82s** across S1, canonical time, source adapter, and S2 segmentation tests;
- real BTC March source-to-S2 evidence-only integration passed;
- the real integration asserted exact segment boundaries, no cross-gap continuity, zero binary confirmations, and witness-only authority.

### 18.5 Next gate

Before using S2 witnesses in S5 candidate-wave representation:

1. run S2 prefix-invariance checks on bounded real-data segments;
2. inspect Module 2.1A's source/engineering-hypothesis boundary and candidate-state behavior across regimes;
3. define how no-trade, missing, and unresolved-volume states remain visible to downstream structural reasoning;
4. inspect S5's exact representation-spec and policy-artifact prerequisites;
5. do not create a binary swing hierarchy or authorize S5 with an invented policy.

The S2 output is now a real-data witness stream, not an authoritative market-structure label and not a trading edge.


---

## 19. CI separation — contract tests vs full archive audit

The previous single workflow ran the 376-file archive audit and all-eight-symbol object construction on every MUF source/test edit. That caused redundant heavy runs while iterating on adapter code.

The CI responsibilities are now separated:

- `.github/workflows/test_muf_contracts.yml`
  - triggers on MUF source/test changes;
  - runs S1, InformationKey, HALAL 5m adapter, and S2 tests;
  - runs the real BTC March source-to-S2 evidence-only integration;
  - completed successfully in run `48275816326`.

- `.github/workflows/audit_halal_spot_data.yml`
  - triggers on raw archive, event-ledger, data-audit script/test changes, or manual dispatch;
  - installs the Trading Intelligence package;
  - validates all eight real symbol archive timelines;
  - runs the complete 376-file data-integrity audit and retains its artifact.

This keeps fast software regression checks separate from the intentionally strict, slower real-data completeness gate. The full archive audit remains red until the source coverage findings are resolved or explicitly accepted under a documented research-window policy; a code-test pass cannot turn incomplete market history into complete data.
