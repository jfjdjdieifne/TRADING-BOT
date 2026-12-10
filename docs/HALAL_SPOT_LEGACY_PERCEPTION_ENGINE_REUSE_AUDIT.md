# HALAL SPOT — Legacy SMC V5/V6 Perception Package Reuse Audit

**Status:** read-only source audit; not integrated into HALAL SPOT.  
**Target:** `smc_v4_multisleeve_package/engine/`  
**Purpose:** determine whether the existing Visual Perception / Liquidity / Regime / Strategy Brain code can be reused safely in the new long-only Spot engine.

## Executive verdict

Do **not** import this package as the new HALAL SPOT perception core yet. It contains useful ideas and some good incremental components, but its current "causal / zero-lookahead / scale-free" claims are stronger than what the implementation and tests establish.

Three blockers are material:

1. **Future-dependent swing attributes:** `VisualPerceptionEngine.detect_causal_swings` uses the full input series to compute peak prominence, the median ATR of the final 100 bars, mitigation and clean-air duration. These can change the properties or presence of a swing that was already confirmed at an earlier cutoff when later bars are appended or mutated.
2. **Uncalibrated fixed constants:** the detector, liquidity mapper, regime filter and strategy brain contain many fixed thresholds, score centers, multipliers and weights. ATR normalization makes a quantity dimensionless; it does not make its chosen constants universal or empirically justified.
3. **Terminology overreach:** continuous scores and pool labels are not equivalent to validated ICT/SMC events. For example, a pool marked `SWEPT_WITH_REJECTION` or a swing with a high `structural_weight` is still a model-defined candidate, not proof of external liquidity, BOS, displacement causality or a valid order block.

## 1. Causality audit — `perception_engine.py`

### 1.1 Full-series peak detection

`VisualPerceptionEngine.detect_causal_swings` first runs a ZigZag-like pass, then calls:

- `find_peaks(high, prominence=min_prom, distance=2)`
- `find_peaks(-low, prominence=min_prom, distance=2)`

The `min_prom` threshold is derived from `median(atr[-100:])`, i.e. the last 100 ATR observations of the supplied series. That value is not available at an earlier historical cutoff. Appending or changing future bars can change the threshold and which earlier peaks pass the topological pass.

The later calculation of `confirm_idx` is a useful causal idea, but it does not make the earlier full-series peak selection or global prominence calculation causal.

### 1.2 Future-dependent mitigation and clean-air

After candidate swings are created, the function scans:

- `high[s.idx + 1:]` for any later breach of a high pivot;
- `low[s.idx + 1:]` for any later breach of a low pivot.

It then assigns `mitigated` and `clean_air_bars` using the entire remaining array through `last_idx = n - 1`. This means a swing confirmed by bar 100 can be marked mitigated because of a breach at bar 500. The returned `structural_weight` then uses that future-derived clean-air value. This is direct lookahead in swing attributes used downstream, even if the pivot's original `idx` and `confirm_idx` remain unchanged.

### 1.3 Output truncation depends on future swings

The function returns `out[-max_swings:]`. With the default `max_swings=60`, a longer future history can push an earlier confirmed swing out of the returned list. A causal snapshot at cutoff must not lose a valid past event merely because more future events were later appended.

### 1.4 Fixed score constants

Examples in the same file include:

- `min_prominence_atr=0.90`, `zigzag_atr_mult=1.25`, EQH/EQL kernel widths `0.12` and `0.35`;
- structural prominence sigmoid center `1.8 ATR`, clean-air center `6 bars`;
- displacement sigmoid centers `1.2 ATR` and `0.60 body/range`;
- rejection-wick centers around `0.42` range and `0.55 ATR`;
- FVG quality center `0.35 ATR`.

These may be useful research hypotheses, but the code does not establish them as market invariants. They must be exposed as model parameters, tested across assets/timeframes/regimes, and subjected to sensitivity analysis—not treated as universal definitions.

## 2. Liquidity mapper audit — `liquidity_mapper.py`

Useful concepts:
- stable pool IDs;
- explicit pool lifecycle states;
- prior-day/prior-week and session highs/lows;
- incremental period-close emission.

Concerns:
- Tier weights are hard-coded (e.g. 0.95/0.78/0.65; session and prior-period pools use fixed 0.98/0.92/0.80/0.78 weights).
- EQH/EQL becomes a pool at a fixed `eq_score >= 0.45`; only the last 16 swings are considered.
- 4H and 1H swings receive fixed multipliers 0.90 and 0.72.
- Asia is fixed to 00:00–07:59 UTC and London to 08:00–12:59 UTC. London local-session boundaries shift with daylight saving; fixed UTC windows are not year-round London-local session definitions.
- A pool moves out of `UNTAPPED` after one touch classification. That may be a valid single-consumption model, but it needs a documented lifecycle and must distinguish a wick raid, close acceptance, retest and later invalidation.

The useful part to salvage is the stable pool identity and incremental session/period lifecycle. The weights, thresholds and session calendar should not be copied as truth.

## 3. Regime filter audit — `regime_filter.py`

The module contains potentially useful descriptive features:
- Kaufman Efficiency Ratio;
- Bollinger/Keltner squeeze ratio;
- time-of-day relative volume using shifted prior same-slot observations;
- range position;
- body/range and effort-versus-result features.

However, the decision semantics contain fixed values such as:
- KER period 20; mid-chop KER below 0.25 and range position 0.25–0.75;
- BB/KC periods and multipliers 20 / 2.0 / 1.5;
- recent squeeze minimum over 6 bars and compression ratio 0.98;
- RVOL center 1.6; body/range center 0.65; absorption RVOL center 1.8.

The time-of-day RVOL shift is a good causal implementation detail. The categorical regime decisions and scores still require asset/timeframe sensitivity and must not be adopted as universal market truth.

## 4. Strategy brain audit — `strategy_brain.py`

The adversarial cross-examiner is an interesting architecture: it explicitly represents thesis evidence, contradiction penalties, opposing HTF walls and sweep decay. But it hard-codes `grace_bars=2`, `decay_lambda=0.55`, thesis/prosecutor weights, conviction threshold `0.52`, clearance values in R, KER and RVOL thresholds, and several hard vetoes.

This is a parameterized rule engine, not a parameter-free understanding engine. It may be useful as an experimental hypothesis generator, but its weights and vetoes must be justified by causal evidence and out-of-sample stability before use.

## 5. Existing tests do not prove full-state causality

`tests/test_v5_topological_engine.py::test_causal_swings_zero_lookahead` mutates future bars and compares only:

- swing `idx`;
- `confirm_idx`;
- `side`;
- `price`.

It does **not** compare `prominence_atr`, `clean_air_bars`, `mitigated`, `structural_weight`, or whether the same earlier swing remains in the returned set. Those are precisely the fields affected by the full-series calculations above.

A new adversarial audit script has been added:
`بوت الاستثمار/tools/audit_existing_perception_engine_causality.py`

It compares all returned swing fields for events confirmed by a fixed cutoff after changing only later bars. Its output is written to `spot-forensic-reconciliation/legacy_perception_causality_audit.json` by the combined forensic workflow.

## 6. Reuse decision

| Component | Decision | Reason |
|---|---|---|
| ATR computation | Reuse after parity test | Deterministic and causal when computed incrementally |
| ZigZag-like confirmed pivots | Research candidate | Needs prefix-invariance tests and a documented confirmation contract |
| `find_peaks` topological pass | Rebuild | Current global threshold/prominence is future-dependent |
| Mitigation / clean-air | Rebuild incrementally | Must be evaluated only through the current cutoff |
| EQH/EQL kernel | Research candidate | Keep raw distances and evidence; do not promote a fixed score threshold to truth |
| Liquidity pool IDs/lifecycle | Salvage architecture | Add per-pool interaction IDs and explicit state transitions |
| Session calendar | Rebuild | Use timezone-aware exchange/session calendars and DST |
| KER / squeeze / RVOL | Keep as descriptive features | Do not turn fixed cutoffs into universal vetoes |
| Bayesian/confluence scoring | Defer | Scores and weights need calibration and robust walk-forward evidence |

## 7. Required gate before integration

A replacement perception layer must pass:

1. **Prefix invariance:** for every cutoff, append or mutate future bars; all events already knowable by the cutoff must retain identical identity, timestamps, price geometry and attributes.
2. **Known-at discipline:** distinguish event occurrence time from the time the event became knowable.
3. **Pool lifecycle:** separate pool identity from repeated interactions; no stale interaction can refresh the age of a consumed pool without a defined causal re-arming event.
4. **Causal structure:** a BOS/MSS candidate must reference a previously confirmed opposing swing and have an explicit close-through event; displacement and FVG must be causally linked to that break if the narrative claims they caused it.
5. **Range coherence:** premium/discount must use a coherent chronological swing pair, not unrelated latest high/low values.
6. **Sensitivity reporting:** show how pivot/event descriptions vary across parameterizations; never select the variant that best explains past winners.
7. **Multi-school evidence:** ICT, classic price action, Wyckoff, auction/market profile, volume-spread and SMT should contribute separate observations and counter-evidence, not be collapsed prematurely into a single score.
8. **No-trade output:** uncertainty or conflicting evidence is a valid result.

**Bottom line:** reuse ideas, not the current scoring implementation. HALAL SPOT's new perception layer should be built as a causal evidence graph over raw OHLCV, with the legacy SMC package retained as a comparison model until it passes the same tests.


## Adversarial future-mutation result — reproduced in CI

The new audit script ran successfully in the forensic workflow. It kept the first 361 OHLC bars byte-identical and changed only the 239 bars strictly after the cutoff.

- Workflow run: https://github.com/jfjdjdieifne/TRADING-BOT/actions/runs/48600939142
- Artifact ID: `16431698141`
- Artifact SHA256: `14e05036b108d7095107d5140ef0712b66ef936475bb12d37fc2b2275cac1e03`
- Prefix-confirmed swings: 100
- Same swings returned by the future-mutated full run after filtering to `confirm_idx <= cutoff`: 100
- Swings with at least one changed field: **16/100**
- Changed fields: `clean_air_bars` on 16, `mitigated` on 16, `structural_weight` on 5.
- With the production default `max_swings=60`, the prefix returned 60 swings, while the full future-mutated run retained only 48 swings confirmed by the cutoff: **12 earlier confirmed swings disappeared** from the returned history.

The prefix OHLC was verified unchanged. Therefore the differences are caused only by future information. `future_invariance_pass=false`.

This is a reproducible causality failure, not a performance opinion. The legacy module must not be used as the new engine's authoritative swing/liquidity source until the full-state prefix-invariance defects and the output truncation are corrected.


### 2.1 Liquidity-pool state transition bug: weak close-through is silently marked broken

In `LiquidityPoolMapper.step_bar`, when price trades through a pool and closes beyond it:

- a strong displacement path sets `BROKEN_WITH_DISPLACEMENT` and appends the pool to `triggered`;
- the weak/marginal path also sets `BROKEN_WITH_DISPLACEMENT`, stamps `event_bar`, records the extreme and assigns a fixed 0.30 score;
- but the weak path does **not** append the pool to `triggered`, and it does not actually wait for the "next bar rejects" condition mentioned in its comment.

The same pattern exists symmetrically for both sides. Thus a weak close-through can silently consume a pool as if it were broken with displacement, even though the stated next-bar rejection has not happened and no trigger event is emitted. This is a state-machine inconsistency, not just a calibration concern.

A replacement must distinguish at least:
- wick-through + close back inside (rejection candidate);
- close accepted beyond the level (break/acceptance candidate);
- marginal close where the next bar is still unresolved;
- later confirmation, rejection or invalidation.

Do not set a terminal pool status while the stated confirming event is still in the future.
