# HALAL Spot 5m → MUF S1 Adapter V1

**Status:** implemented; synthetic contract tests pass; all eight real 47-month symbol archives verified.  
**Scope:** source normalization and causal S1 fact construction only. Not a detector, trading strategy, or profitability claim.

## Purpose

The HALAL Spot research stack stores normalized Binance Spot 5m monthly gzip archives. The existing Binance source adapter in this package is specifically a 1m, 12-column, microsecond-timestamp contract and is not a drop-in parser for these 5m six-column files.

This adapter bridges the existing 5m archives into the existing MUF S1 factual price-path contract without changing the source archives or creating a second causal clock.

## Source contract

- Market: Binance Spot.
- Interval: 5 minutes.
- Input schema, exact order: Datetime,Open,High,Low,Close,Volume.
- Datetime is a timezone-aware UTC bar-open timestamp.
- Availability is the completed-bar instant: Datetime + 5 minutes.
- Volume is retained as base-asset volume metadata.
- Monthly files must be passed in unique, ascending, contiguous month order.
- Rows must already be unique, strictly increasing, 5m-aligned, finite, positive-price, nonnegative-volume, and satisfy the OHLC envelope.
- The adapter rejects malformed rows, duplicates, out-of-order rows, naive timestamps, and invalid OHLCV. It never sorts, deduplicates, forward-fills, or repairs.

## Minimal use

Run from project/trading_project after installing the package:

    from pathlib import Path

    from trading_system.market_understanding.halal_spot_5m_adapter import (
        load_halal_spot_5m_archives,
    )

    symbol = "BTCUSDT"
    archive_dir = Path("../../بوت الاستثمار/data/binance_5m") / f"{symbol}_5m"
    archives = sorted(archive_dir.glob("*.csv.gz"))

    dataset = load_halal_spot_5m_archives(
        archives,
        symbol=symbol,
        event_ledger_path=Path(
            "../../بوت الاستثمار/data/events/binance_spot_maintenance_events.json"
        ),
    )

    print(dataset.coverage_status)
    print(dataset.missing_by_classification)

    # Optional: feed observed OHLC facts into the existing S1 stream.
    # No absent bar is synthesized. Volume/activity remain on dataset.observations.
    s1_stream = dataset.build_s1_stream()

The S1 stream should be processed one symbol/timeline at a time. The complete real-data adapter load was exercised sequentially for all eight symbols. A full 409k-fact-per-symbol S1 stream replay has not yet been benchmarked for memory/runtime. Do not assume that a full eight-symbol S1 replay is cheap.

## Causal semantics

For each observed bar:

- bar_open_time_utc preserves the source bar origin;
- availability_key.event_time_utc is the bar close;
- availability_key.information_phase is COMPLETED_ROW_AVAILABLE;
- bar_position is the slot position on the complete expected 5m close-time grid, not the compressed observed-row number;
- source_identity is HALAL_SPOT_BINANCE_5M_NORMALIZED_ARCHIVE/V1;
- dataset_identity is a SHA-256 over the ordered monthly archive hashes;
- published_bar_record_ref identifies the source file hash, row number, and bar-open time.

The DeclaredGrid includes expected slots even when the archive has no row for them. This lets S1 distinguish observed adjacency from expected-grid continuity without filling the missing interval.

The timeline ID is scoped to symbol, 5m interval, and first-month origin. Cross-symbol comparisons remain prohibited by direct InformationKey comparison; SMT needs a separately specified common-time join.

## Activity and missingness states

Observed rows retain volume/activity sidecar metadata:

- TRADED: volume greater than zero.
- NO_TRADE_FLAT: zero volume and exact Open = High = Low = Close.
- UNRESOLVED_ZERO_VOLUME_PRICE_MOVEMENT: zero volume but OHLC is not flat.

Missing expected slots are not bars and are not converted into OHLC facts:

- POST_HOC_EVENT_ALIGNMENT: the timestamp falls inside a source-verified venue event window; retrospective only.
- DATASET_HEAD_NOT_PRESENT.
- DATASET_TAIL_NOT_PRESENT.
- UNEXPLAINED_INTERNAL_GAP.

The Binance Spot maintenance event ledger is retrospective provenance. It is not inserted into InformationKey and must not be treated as information known to a trading decision before its independently verified publication time.

## Current real-data result

The real-data adapter validation reads all 47 monthly archives (2023-01 through 2026-11) for each of ADAUSDT, AVAXUSDT, BNBUSDT, BTCUSDT, ETHUSDT, LINKUSDT, SOLUSDT, and XRPUSDT. Each symbol produced the same coverage counts:

- expected 5m slots: 411,840;
- observed source rows: 409,232;
- flat zero-volume rows: 14;
- post-hoc event-aligned absent slots: 16;
- trailing unavailable slots: 2,592;
- unresolved zero-volume price-movement rows: 0;
- event-scope conflicts: 0.

The 2026-11 tail ends at 2026-11-21 23:55 UTC for every symbol. The 16 March 24 absent slots align with the source-verified Binance Spot maintenance event. Neither interval is forward-filled.

## Explicit non-goals

This adapter does not:

- infer swings, BOS/MSS, liquidity pools, FVGs, order blocks, or trade intent;
- aggregate HTF candles;
- implement cross-symbol SMT joins;
- convert retrospective maintenance metadata into a live trading signal;
- change HALAL Spot's existing loader or strategy runner;
- alter V60, frozen baselines, or main;
- certify edge, execution, or profitability.


## S2 evidence-only swing witnesses

The adapter can reuse the existing Module 2.1A detector through the existing MUF S2 witness adapter:

    segments = dataset.contiguous_traded_segments()
    witnesses = dataset.build_s2_evidence_only_segments()

Segmentation is an input-integrity requirement, not a swing rule:

- only rows with positive source volume enter S2 segments;
- a zero-volume flat row closes the current segment;
- a zero-volume price-moving row is unresolved and closes the current segment;
- any missing expected 5m position splits adjacent observations into separate segments;
- no segment is allowed to bridge a non-traded row or a missing grid slot.

The detector is invoked with no confirmation policy. Its output is therefore EVIDENCE_ONLY_NOT_CONFIGURED: candidate witnesses only, no binary swing-event witnesses, and WITNESS_ONLY_NOT_MUF_AUTHORITATIVE authority.

Module 2.1A tracks one alternating wick-extreme candidate. It does not classify HH/HL/LH/LL, BOS/CHoCH, liquidity, zones, or trade signals. Candidate-side counts are detector state, not directional market labels.

Real BTCUSDT March 2023 validation produced two segments around the zero-volume/maintenance interval:

- positions 0–6,761: 6,762 traded observations;
- positions 6,792–8,927: 2,136 traded observations;
- total S2 candidate witnesses: 8,898;
- binary swing-event witnesses: 0.

The 14 zero-volume flat rows and 16 absent event-aligned slots remain explicit in the source dataset; they are not passed as traded bars to S2. This is not yet a complete multi-scale swing hierarchy or a trading signal.
