from __future__ import annotations

import csv
import gzip
import json
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from trading_system.research.information_time import InformationPhase
from trading_system.market_understanding.detector_witness import (
    AUTHORITY_STATUS_WITNESS_ONLY,
    WITNESS_MODE_EVIDENCE_ONLY,
)
from trading_system.market_understanding.halal_spot_5m_adapter import (
    HalalSpot5mCoverageError,
    HalalSpot5mSchemaError,
    MarketActivityState,
    MissingSlotClassification,
    load_halal_spot_5m_archives,
)


def month_grid(month: str) -> list[datetime]:
    start = datetime.strptime(month, "%Y-%m").replace(tzinfo=timezone.utc)
    if start.month == 12:
        end = start.replace(year=start.year + 1, month=1)
    else:
        end = start.replace(month=start.month + 1)
    result = []
    current = start
    while current < end:
        result.append(current)
        current += timedelta(minutes=5)
    return result


def write_archive(
    path: Path,
    month: str,
    *,
    missing_indices: set[int] | None = None,
    zero_volume_indices: set[int] | None = None,
    unresolved_zero_volume_indices: set[int] | None = None,
    duplicate_index: int | None = None,
    naive_timestamp: bool = False,
    include_indices: set[int] | None = None,
) -> None:
    missing_indices = missing_indices or set()
    zero_volume_indices = zero_volume_indices or set()
    unresolved_zero_volume_indices = unresolved_zero_volume_indices or set()
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["Datetime", "Open", "High", "Low", "Close", "Volume"])
        for index, bar_open in enumerate(month_grid(month)):
            if include_indices is not None and index not in include_indices:
                continue
            if index in missing_indices:
                continue
            stamp = bar_open.strftime("%Y-%m-%d %H:%M:%S")
            if not naive_timestamp:
                stamp += "+00:00"
            if index in zero_volume_indices:
                values = (100.0, 100.0, 100.0, 100.0, 0.0)
            elif index in unresolved_zero_volume_indices:
                values = (100.0, 102.0, 99.0, 101.0, 0.0)
            else:
                values = (100.0, 101.0, 99.0, 100.5, 1.0)
            row = [stamp, *values]
            writer.writerow(row)
            if duplicate_index == index:
                writer.writerow(row)


def write_event_ledger(path: Path, start: str, resume: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": "1.0.0",
        "records": [{
            "event_id": "SYNTHETIC_SPOT_HALT",
            "venue": "BINANCE",
            "product_scope": "SPOT_ONLY",
            "event_start_utc": start,
            "event_resume_utc": resume,
            "event_information_availability": {
                "decision_use": "RETROSPECTIVE_DATA_INTEGRITY_CLASSIFICATION_ONLY"
            }
        }]
    }
    path.write_text(json.dumps(payload), encoding="utf-8")


def load_one(path: Path, symbol: str = "BTCUSDT", event_path: Path | None = None):
    return load_halal_spot_5m_archives(
        [path],
        symbol=symbol,
        event_ledger_path=event_path,
    )


def test_bar_open_maps_to_completed_bar_availability_and_full_declared_grid(tmp_path: Path) -> None:
    path = tmp_path / "BTCUSDT_5m" / "2023-01.csv.gz"
    write_archive(path, "2023-01")
    dataset = load_one(path)

    assert len(dataset.expected_close_index) == 8928
    assert len(dataset.declared_grid.expected_keys) == 8928
    first = dataset.observations[0]
    assert first.bar_open_time_utc == pd.Timestamp("2023-01-01T00:00:00Z")
    assert first.availability_key.event_time_utc == pd.Timestamp("2023-01-01T00:05:00Z")
    assert first.availability_key.information_phase is InformationPhase.COMPLETED_ROW_AVAILABLE
    assert first.availability_key.bar_position == 0
    assert dataset.observations[-1].availability_key.bar_position == 8927
    assert dataset.coverage_status == "COMPLETE"


def test_maintenance_gap_and_flat_zero_volume_rows_remain_explicit(tmp_path: Path) -> None:
    path = tmp_path / "BTCUSDT_5m" / "2023-03.csv.gz"
    event_path = tmp_path / "events.json"
    march_24_offset = 23 * 288
    zero_rows = set(range(march_24_offset + 138, march_24_offset + 152))  # 11:30 through 12:35 UTC
    absent_rows = set(range(march_24_offset + 152, march_24_offset + 168))  # 12:40 through 13:55 UTC
    write_archive(
        path,
        "2023-03",
        missing_indices=absent_rows,
        zero_volume_indices=zero_rows,
    )
    write_event_ledger(
        event_path,
        "2023-03-24T11:27:00Z",
        "2023-03-24T14:00:00Z",
    )
    dataset = load_one(path, event_path=event_path)

    assert dataset.no_trade_flat_count == 14
    assert dataset.unresolved_zero_volume_count == 0
    assert dataset.missing_by_classification == {
        MissingSlotClassification.POST_HOC_EVENT_ALIGNMENT.value: 16
    }
    assert dataset.coverage_status == "EVENT_ALIGNED_GAPS"
    assert all(
        row.retrospective_event_id == "SYNTHETIC_SPOT_HALT"
        for row in dataset.observations
        if row.activity_state is MarketActivityState.NO_TRADE_FLAT
    )
    after_resume = next(
        row for row in dataset.observations
        if row.bar_open_time_utc == pd.Timestamp("2023-03-24T14:00:00Z")
    )
    assert after_resume.activity_state is MarketActivityState.TRADED
    assert dataset.maintenance_events[0].decision_availability == (
        "RETROSPECTIVE_DATA_INTEGRITY_CLASSIFICATION_ONLY"
    )


def test_s1_stream_accepts_sparse_observed_facts_without_filling_grid(tmp_path: Path) -> None:
    path = tmp_path / "BTCUSDT_5m" / "2023-01.csv.gz"
    write_archive(path, "2023-01", include_indices=set(range(100)) | {8927})
    dataset = load_one(path)

    stream = dataset.build_s1_stream()
    assert stream.accepted_count == 101
    assert [key.bar_position for key in stream.accepted_keys[:3]] == [0, 1, 2]
    assert stream.accepted_keys[99].bar_position == 99
    assert stream.accepted_keys[-1].bar_position == 8927
    assert len(dataset.missing_slots) == 8827


def test_unexplained_internal_gap_is_not_promoted_to_maintenance(tmp_path: Path) -> None:
    path = tmp_path / "ETHUSDT_5m" / "2023-03.csv.gz"
    write_archive(path, "2023-03", missing_indices={200})
    dataset = load_one(path, symbol="ETHUSDT")

    assert dataset.missing_by_classification == {
        MissingSlotClassification.UNEXPLAINED_INTERNAL_GAP.value: 1
    }
    assert dataset.coverage_status == "UNEXPLAINED_INTERNAL_GAPS"


def test_zero_volume_with_price_movement_remains_unresolved(tmp_path: Path) -> None:
    path = tmp_path / "SOLUSDT_5m" / "2023-01.csv.gz"
    write_archive(path, "2023-01", unresolved_zero_volume_indices={0})
    dataset = load_one(path, symbol="SOLUSDT")

    assert dataset.unresolved_zero_volume_count == 1
    assert dataset.observations[0].activity_state is (
        MarketActivityState.UNRESOLVED_ZERO_VOLUME_PRICE_MOVEMENT
    )


def test_duplicate_timestamp_is_rejected_not_deduplicated(tmp_path: Path) -> None:
    path = tmp_path / "BTCUSDT_5m" / "2023-01.csv.gz"
    write_archive(path, "2023-01", duplicate_index=2)
    with pytest.raises(HalalSpot5mCoverageError, match="DUPLICATE_BAR_OPEN"):
        load_one(path)


def test_naive_timestamp_is_rejected_without_timezone_assumption(tmp_path: Path) -> None:
    path = tmp_path / "BTCUSDT_5m" / "2023-01.csv.gz"
    write_archive(path, "2023-01", naive_timestamp=True)
    with pytest.raises(HalalSpot5mSchemaError, match="TIMEZONE_AWARE_TIMESTAMP_REQUIRED"):
        load_one(path)


def test_positions_continue_across_month_boundary(tmp_path: Path) -> None:
    jan = tmp_path / "BTCUSDT_5m" / "2023-01.csv.gz"
    feb = tmp_path / "BTCUSDT_5m" / "2023-02.csv.gz"
    write_archive(jan, "2023-01")
    write_archive(feb, "2023-02")
    dataset = load_halal_spot_5m_archives(
        [jan, feb],
        symbol="BTCUSDT",
    )

    assert len(dataset.expected_close_index) == 8928 + 8064
    feb_first = dataset.observations[8928]
    assert feb_first.bar_open_time_utc == pd.Timestamp("2023-02-01T00:00:00Z")
    assert feb_first.availability_key.bar_position == 8928
    assert dataset.observations[-1].availability_key.bar_position == 8928 + 8063
    assert dataset.coverage_status == "COMPLETE"


def test_positive_volume_inside_retrospective_halt_is_flagged_not_discarded(tmp_path: Path) -> None:
    path = tmp_path / "BTCUSDT_5m" / "2023-03.csv.gz"
    event_path = tmp_path / "events.json"
    march_24_offset = 23 * 288
    event_bar_index = march_24_offset + 138
    write_archive(path, "2023-03", include_indices={event_bar_index})
    write_event_ledger(
        event_path,
        "2023-03-24T11:27:00Z",
        "2023-03-24T14:00:00Z",
    )
    dataset = load_one(path, event_path=event_path)

    assert dataset.event_scope_conflict_count == 1
    assert dataset.observations[0].activity_state is MarketActivityState.TRADED
    assert dataset.observations[0].retrospective_event_id == "SYNTHETIC_SPOT_HALT"


def test_s2_evidence_only_witnesses_never_bridge_missing_or_no_trade_slots(tmp_path: Path) -> None:
    path = tmp_path / "BTCUSDT_5m" / "2023-01.csv.gz"
    write_archive(
        path,
        "2023-01",
        include_indices={0, 1, 2, 4, 5, 6, 8, 9},
        zero_volume_indices={4},
    )
    dataset = load_one(path)

    segments = dataset.contiguous_traded_segments()
    positions = [
        [item.availability_key.bar_position for item in segment]
        for segment in segments
    ]
    assert positions == [[0, 1, 2], [5, 6], [8, 9]]

    witnesses = dataset.build_s2_evidence_only_segments()
    assert len(witnesses) == 3
    for segment in witnesses:
        bundle = segment.witness_bundle
        assert bundle.witness_mode == WITNESS_MODE_EVIDENCE_ONLY
        assert bundle.swing_event_witnesses == ()
        assert len(bundle.candidate_witnesses) == segment.observation_count
        assert all(
            item.authority_status == AUTHORITY_STATUS_WITNESS_ONLY
            and item.confirmed_event_on_bar is False
            for item in bundle.candidate_witnesses
        )
