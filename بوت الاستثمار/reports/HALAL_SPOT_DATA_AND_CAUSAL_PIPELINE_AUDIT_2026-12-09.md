# HALAL SPOT — Data Integrity and Causal Pipeline Audit

**Date:** 2026-12-09  
**Branch:** `arena/32ffea77-trading-bot`  
**Audited commit:** `00d8a92a046d662090d4e93fc8f55b52caff38a6`  
**Overall data status:** `PARTIAL`  
**Software/CI status:** `PASS`

## 1. Scope and evidence

The audit is read-only against the tracked Binance Spot 5m archives. It does not sort, deduplicate, fill, rewrite, or otherwise repair source files.

- GitHub Actions run: https://github.com/jfjdjdieifne/TRADING-BOT/actions/runs/48366409337
- Immutable workflow artifact: https://github.com/jfjdjdieifne/TRADING-BOT/actions/runs/48366409337/artifacts/16314903738
- Artifact SHA-256: `64d526eafea95807ce2cfad51e95e3f355b20185aa62a0a3b4ea65083d91bf07`
- SHA-256 of the 376-line file manifest: `1be1880a0537bc8f8469f1eb4f7ce399b9c88165c64223e2b0bbfcc8d7ce3abe`
- Artifact retention expiry: 2027-03-09.

The artifact contains:
- `spot_data_integrity_report.json`
- `spot_data_integrity_summary.md`
- `spot_data_integrity_manifest.sha256`
- `strict_pipeline_comparison.json`

## 2. Dataset audit

Coverage: 8 symbols × 47 monthly archives = **376 expected files**, January 2023 through November 2026.

| Measure | Result |
|---|---:|
| Files discovered | 376 |
| Files PASS | 360 |
| Files PARTIAL | 16 |
| Files FAIL | 0 |
| Expected files missing | 0 |
| Observed 5m rows | 3,273,856 |
| Missing expected 5m slots | 20,864 |
| Internal missing slots | 128 |
| Trailing missing slots | 20,736 |
| Duplicate timestamps | 0 |
| Invalid OHLC envelopes | 0 |
| Zero-volume rows | 112 |
| Zero-volume flat rows | 112 |
| Unclassified zero-volume flat rows | 0 |

Additional checks found zero malformed rows, non-finite rows, non-positive prices, negative-volume rows, out-of-order timestamps, misaligned timestamps, out-of-month timestamps, and zero-volume rows with price movement.

**Interpretation:** the data files are structurally clean where coverage exists, but the dataset is not complete. A green workflow means the audit completed successfully; it does not mean the data status is PASS.

### 2.1 March 24, 2023 event-aligned gap

For each of the eight symbols:
- 16 missing 5m bar-open slots, from 12:40 through 13:55 UTC.
- 14 zero-volume, flat-OHLC observations, from 11:30 through 12:35 UTC.
- All internal missing slots and all zero-volume flat observations are aligned with the documented Spot maintenance event in `بوت الاستثمار/data/events/binance_spot_maintenance_events.json`.
- No synthetic candles were created.
- The event alignment is retrospective data annotation, not a trading signal or proof about individual executions.

Across all symbols this is 128 internal missing slots and 112 zero-volume flat observations. There are 104 consecutive repeated OHLCV rows after the first row in each repeated sequence.

### 2.2 November 2026 archive tail

Each November 2026 symbol file contains 6,048 rows against 8,640 expected, ending at 2026-11-21 23:55 UTC. This leaves 2,592 trailing slots missing per symbol, 20,736 in total.

This is an incomplete archive tail, not an internal market-data gap. It was not filled or extrapolated.

## 3. Higher-timeframe completeness defect

The legacy `resample_causal_tf` resampler can emit a higher-timeframe candle when fewer than the expected number of 5m constituents are present. This is not automatically look-ahead, but it can create an incomplete factual OHLC representation.

An additive, opt-in `resample_causal_tf_complete` path now:
- checks a unique, ordered source grid;
- checks source interval alignment on the UTC timeline, independent of Pandas datetime storage resolution;
- aggregates on UTC timeframe boundaries;
- retains only bins with every expected source constituent;
- does not fill missing bars or mutate the source DataFrame.

On all eight real histories, the strict completeness path excluded exactly one incomplete bin per symbol in each of 15m, 30m, 1h, and 4h, and no 5m bins:
- 15m end: 2023-03-24 12:45 UTC
- 30m end: 2023-03-24 13:00 UTC
- 1h end: 2023-03-24 13:00 UTC
- 4h end: 2023-03-24 16:00 UTC

No other incomplete observed bins were found in the audited histories.

## 4. Zero-volume flat observations

A factual mask now identifies only rows where:
`Volume == 0` and `Open == High == Low == Close`.

The optional `exclude_zero_volume_flat` path preserves the raw source and maps the derived bars' `first_1m_pos` / `last_1m_pos` back to original source positions. It does not infer intrabar chronology.

On the eight real histories, this mask identifies exactly 14 rows per symbol. Excluding those rows from derived price-discovery streams removes, per symbol:
- 14 5m bars
- 5 15m bins
- 3 30m bins
- 2 1h bins
- 2 4h bins

This is an experimental representation mode, not the default. It removes rows from derived streams and therefore changes the derived bar sequence; a future detector-level validity mask that preserves the full time grid may be preferable before accepting it as the canonical runtime behavior.

## 5. Controlled strategy differential

The same v36 runner and configuration were run over 2023-03-01 through 2023-04-14 (end exclusive 2023-04-15), with 60 days warm-up, under three data modes.

| Mode | Trades | Final simulated equity | Fees |
|---|---:|---:|---:|
| Legacy loader/resampler | 57 | $237.1625 | $12.4021 |
| Strict source + complete HTF | 56 | $230.7810 | $12.0267 |
| Strict + zero-volume-flat exclusion | 57 | $231.5859 | $12.2580 |

These figures are **not profitability evidence**. They are a controlled, short-window sensitivity test showing that incomplete HTF bins and zero-volume flat observations can change downstream strategy state.

### 5.1 Legacy vs strict completeness

- 54 common entry identities; 3 legacy-only; 2 strict-only.
- 23 common trade records changed; 31 remained identical.
- 6,133 common equity rows changed.
- Maximum absolute equity difference: $6.7596.
- Strict final equity was $6.3815 lower in this window.

One material example: ETHUSDT 1h entry at 2023-03-24 18:00 UTC exited in the legacy run at 21:00 as `STRUCT_PROFIT` (+$2.9630), but in the strict run at 22:00 as `BREAKEVEN` (−$0.00045).

### 5.2 Strict completeness vs strict plus zero-volume-flat exclusion

- 53 common entry identities; 3 strict-only; 4 flat-exclusion-only.
- 22 common trade records changed; 31 remained identical.
- 4,405 common equity rows changed.
- Maximum absolute equity difference: $3.2720.
- The flat-exclusion variant ended $0.8049 higher than strict completeness in this short window.

The direction of these differences does not establish that any mode is more profitable or more correct as a trading strategy. It establishes that the representation choice materially affects downstream decisions and must be versioned and evaluated.

## 6. Code delivered

- `بوت الاستثمار/tools/audit_spot_data_integrity.py` — read-only 5m integrity audit, JSON report, Markdown summary, SHA-256 manifest.
- `بوت الاستثمار/tests/test_spot_data_integrity.py` — synthetic integrity and event-ledger tests.
- `بوت الاستثمار/engine/causal_primitives.py` — strict source loader, complete HTF resampler, zero-volume-flat mask, UTC alignment and original-position provenance.
- `بوت الاستثمار/tests/test_causal_resample_completeness.py` — completeness, prefix invariance, timezone, source immutability, and position mapping tests.
- `بوت الاستثمار/strategy_v36_ict_champion.py` — research-only environment toggles:
  - `HALAL_SPOT_STRICT_DATA_PIPELINE=1`
  - `HALAL_SPOT_EXCLUDE_ZERO_VOLUME_FLAT=1` (requires strict mode)
- `بوت الاستثمار/tools/compare_strict_data_pipeline.py` — three-mode differential harness.
- `بوت الاستثمار/build_5m_from_1m.py` — optional `--strict` source checks and complete 5m aggregation.
- `بوت الاستثمار/tests/test_build_5m_from_1m.py` — strict builder tests.

Strict builder behavior is opt-in. By default it writes to `data/binance_5m_strict`, not over the existing `data/binance_5m` archive. Its strict path rejects duplicate, unordered, misaligned, and out-of-month 1m source rows; reports missing 1m slots; and excludes partial 5m aggregates.

## 7. CI result and guardrails

The successful workflow run above completed all steps:
- synthetic adversarial tests;
- Trading Intelligence package installation;
- strategy runner compilation;
- strict causal resampling tests;
- strict 1m-to-5m builder tests;
- strict HTF checks on all eight real histories;
- three-mode strategy differential;
- MUF adapter validation on all eight real Spot histories;
- audit of all 376 monthly archives;
- summary publication and artifact upload.

**No raw 5m source archive was rewritten. No V60 baseline was changed. No merge or push to `main` was performed.** The legacy pipeline remains the default; strict modes are opt-in and separately recorded.

## 8. Remaining research debt

1. Run the strict-vs-legacy differential over the full 2023–2026 history and across the existing IS / B_open / OOS_C splits before considering any default change.
2. Restore or fetch the missing November 22–30, 2026 archive tail from a verified source; never synthesize it.
3. The current checkout contains no `.csv.gz.ref` official 5m reference artifacts, and the raw 1m source archives were not available for this pass. Therefore this audit does not certify upstream source equivalence or rerun the strict 1m builder on real raw archives.
4. Decide whether zero-volume-flat observations should be excluded through a detector-level validity mask that preserves the full time grid, rather than relying on the experimental derived-stream exclusion.
5. No profitability, live-execution, or production-readiness claim is made by this audit.
