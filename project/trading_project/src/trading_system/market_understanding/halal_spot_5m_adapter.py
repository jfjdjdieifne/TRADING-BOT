"""Causal source adapter for HALAL Spot's normalized Binance 5m archives.

This is an additive bridge into the existing MUF S1 price-path contract.
It does not detect swings, infer intrabar paths, repair source data, or create
a second causal clock. All availability keys come from the canonical
TimeIndexedTimelineAdapter and are stamped at bar completion (open + 5m).

Maintenance-event labels are retrospective data-integrity annotations only.
They are deliberately not injected into InformationKey or S1 facts as if the
trading system knew the event before its independently established publication
time.
"""
from __future__ import annotations

import csv
import gzip
import hashlib
import json
import math
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Optional, Sequence

import pandas as pd

from trading_system.research.information_time import (
    InformationKey,
    InformationPhase,
    TimeIndexedTimelineAdapter,
)
from trading_system.market_understanding.contracts import SchemaIdentity
from trading_system.market_understanding.price_path import (
    CausalObservationStream,
    DeclaredGrid,
    PublishedOhlcBarFact,
)

INTERVAL = timedelta(minutes=5)
REQUIRED_COLUMNS = ("Datetime", "Open", "High", "Low", "Close", "Volume")
SOURCE_SCHEMA_IDENTITY = SchemaIdentity(
    "HALAL_SPOT_BINANCE_5M_NORMALIZED_ARCHIVE",
    "V1",
)
_MONTH_RE = re.compile(r"^\d{4}-\d{2}$")
_SYMBOL_RE = re.compile(r"^[A-Z0-9]{2,30}USDT$")


class HalalSpot5mAdapterError(Exception):
    """Base adapter error."""


class HalalSpot5mSchemaError(HalalSpot5mAdapterError):
    """Source schema, identity, timestamp, or numeric contract violation."""


class HalalSpot5mCoverageError(HalalSpot5mAdapterError):
    """Duplicate, out-of-order, missing archive month, or grid mapping failure."""


class MarketActivityState(str, Enum):
    TRADED = "TRADED"
    NO_TRADE_FLAT = "NO_TRADE_FLAT"
    UNRESOLVED_ZERO_VOLUME_PRICE_MOVEMENT = "UNRESOLVED_ZERO_VOLUME_PRICE_MOVEMENT"


class MissingSlotClassification(str, Enum):
    POST_HOC_EVENT_ALIGNMENT = "POST_HOC_EVENT_ALIGNMENT"
    DATASET_HEAD_NOT_PRESENT = "DATASET_HEAD_NOT_PRESENT"
    DATASET_TAIL_NOT_PRESENT = "DATASET_TAIL_NOT_PRESENT"
    UNEXPLAINED_INTERNAL_GAP = "UNEXPLAINED_INTERNAL_GAP"


@dataclass(frozen=True)
class MaintenanceEventWindow:
    event_id: str
    start_utc: datetime
    resume_utc: datetime
    venue: str
    product_scope: str
    decision_availability: str

    def __post_init__(self) -> None:
        if not self.event_id or self.start_utc.tzinfo is None or self.resume_utc.tzinfo is None:
            raise HalalSpot5mSchemaError("MAINTENANCE_EVENT_ID_OR_TIME_INVALID")
        if self.start_utc >= self.resume_utc:
            raise HalalSpot5mSchemaError("MAINTENANCE_EVENT_WINDOW_INVALID")
        if self.venue != "BINANCE" or self.product_scope != "SPOT_ONLY":
            raise HalalSpot5mSchemaError("MAINTENANCE_EVENT_SCOPE_UNSUPPORTED")


@dataclass(frozen=True)
class HalalSpot5mFileProvenance:
    month: str
    path: str
    compressed_sha256: str
    row_count: int


@dataclass(frozen=True)
class HalalSpot5mBarObservation:
    bar_open_time_utc: pd.Timestamp
    availability_key: InformationKey
    published_fact: PublishedOhlcBarFact
    volume_base: float
    activity_state: MarketActivityState
    source_file_sha256: str
    source_row_number: int
    retrospective_event_id: Optional[str] = None
    event_scope_conflict: bool = False


@dataclass(frozen=True)
class HalalSpot5mS2SegmentWitness:
    segment_id: str
    first_bar_position: int
    last_bar_position: int
    start_key: InformationKey
    end_key: InformationKey
    observation_count: int
    witness_bundle: Any


@dataclass(frozen=True)
class MissingMarketSlot:
    bar_open_time_utc: pd.Timestamp
    availability_key: InformationKey
    classification: MissingSlotClassification
    retrospective_event_id: Optional[str] = None


@dataclass(frozen=True)
class HalalSpot5mDataset:
    symbol: str
    timeline_id: str
    dataset_identity: str
    source_identity: SchemaIdentity
    expected_close_index: pd.DatetimeIndex
    declared_grid: DeclaredGrid
    observations: tuple[HalalSpot5mBarObservation, ...]
    missing_slots: tuple[MissingMarketSlot, ...]
    source_files: tuple[HalalSpot5mFileProvenance, ...]
    event_ledger_identity: Optional[str]
    maintenance_events: tuple[MaintenanceEventWindow, ...]
    coverage_status: str

    @property
    def no_trade_flat_count(self) -> int:
        return sum(x.activity_state is MarketActivityState.NO_TRADE_FLAT for x in self.observations)

    @property
    def unresolved_zero_volume_count(self) -> int:
        return sum(
            x.activity_state is MarketActivityState.UNRESOLVED_ZERO_VOLUME_PRICE_MOVEMENT
            for x in self.observations
        )

    @property
    def event_scope_conflict_count(self) -> int:
        return sum(x.event_scope_conflict for x in self.observations)

    @property
    def missing_by_classification(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for slot in self.missing_slots:
            counts[slot.classification.value] = counts.get(slot.classification.value, 0) + 1
        return counts

    def activity_for_key(self, key: InformationKey) -> MarketActivityState:
        for observation in self.observations:
            if observation.availability_key == key:
                return observation.activity_state
        raise KeyError("no observed source row for this InformationKey")

    def contiguous_traded_segments(
        self,
    ) -> tuple[tuple[HalalSpot5mBarObservation, ...], ...]:
        """Split at every missing expected slot and every non-traded source row.

        Module 2.1A consumes sequential rows and has no knowledge of this
        archive's volume/missing-slot sidecar. Passing across a gap or a
        zero-volume flat row would make non-adjacent market observations appear
        adjacent. This method creates only exact contiguous TRADED segments.
        """
        segments: list[tuple[HalalSpot5mBarObservation, ...]] = []
        current: list[HalalSpot5mBarObservation] = []
        previous_position: Optional[int] = None
        for observation in self.observations:
            if observation.activity_state is not MarketActivityState.TRADED:
                if current:
                    segments.append(tuple(current))
                    current = []
                previous_position = None
                continue
            position = observation.availability_key.bar_position
            if current and previous_position is not None and position != previous_position + 1:
                segments.append(tuple(current))
                current = []
            current.append(observation)
            previous_position = position
        if current:
            segments.append(tuple(current))
        return tuple(segments)

    def build_s2_evidence_only_segments(self) -> tuple[HalalSpot5mS2SegmentWitness, ...]:
        """Reuse Module 2.1A through S2 in evidence-only mode on safe segments.

        No confirmation policy is supplied. The S2 bundle therefore contains
        candidate witnesses only, zero binary swing events, and
        WITNESS_ONLY_NOT_MUF_AUTHORITATIVE authority. No segment crosses a
        missing 5m slot or a non-traded source row.
        """
        from trading_system.market_understanding.detector_witness import (
            WITNESS_MODE_EVIDENCE_ONLY,
            adapt_detector_witness_stream,
        )

        results: list[HalalSpot5mS2SegmentWitness] = []
        for segment in self.contiguous_traded_segments():
            facts = tuple(item.published_fact for item in segment)
            bundle = adapt_detector_witness_stream(facts)
            if bundle.witness_mode != WITNESS_MODE_EVIDENCE_ONLY:
                raise HalalSpot5mSchemaError("S2_SEGMENT_NOT_EVIDENCE_ONLY")
            if bundle.swing_event_witnesses:
                raise HalalSpot5mSchemaError("S2_EVIDENCE_ONLY_EMITTED_SWING_EVENT")
            first = segment[0]
            last = segment[-1]
            results.append(
                HalalSpot5mS2SegmentWitness(
                    segment_id=(
                        f"{self.timeline_id}:"
                        f"{first.availability_key.bar_position}-"
                        f"{last.availability_key.bar_position}"
                    ),
                    first_bar_position=first.availability_key.bar_position,
                    last_bar_position=last.availability_key.bar_position,
                    start_key=first.availability_key,
                    end_key=last.availability_key,
                    observation_count=len(segment),
                    witness_bundle=bundle,
                )
            )
        return tuple(results)

    def build_s1_stream(self) -> CausalObservationStream:
        """Feed observed OHLC facts to existing S1; never synthesize absent bars.

        Volume/activity metadata remains available on observations and is not
        silently folded into the OHLC-only S1 record schema.
        """
        stream = CausalObservationStream(
            source_identity=self.source_identity,
            dataset_identity=self.dataset_identity,
            declared_grid=self.declared_grid,
        )
        for observation in self.observations:
            stream.accept(observation.published_fact)
        return stream


def _parse_utc_timestamp(raw: str, *, field: str) -> datetime:
    try:
        value = datetime.fromisoformat(raw.strip().replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise HalalSpot5mSchemaError(f"TIMESTAMP_INVALID:{field}:{raw!r}") from exc
    if value.tzinfo is None:
        raise HalalSpot5mSchemaError(f"TIMEZONE_AWARE_TIMESTAMP_REQUIRED:{field}")
    return value.astimezone(timezone.utc)


def _month_bounds(month: str) -> tuple[datetime, datetime]:
    if not isinstance(month, str) or not _MONTH_RE.fullmatch(month):
        raise HalalSpot5mSchemaError(f"MONTH_INVALID:{month!r}")
    start = datetime.strptime(month, "%Y-%m").replace(tzinfo=timezone.utc)
    if start.month == 12:
        end = start.replace(year=start.year + 1, month=1)
    else:
        end = start.replace(month=start.month + 1)
    return start, end


def _next_month(month: str) -> str:
    start, _ = _month_bounds(month)
    if start.month == 12:
        return f"{start.year + 1:04d}-01"
    return f"{start.year:04d}-{start.month + 1:02d}"


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _load_maintenance_events(path: Optional[Path]) -> tuple[tuple[MaintenanceEventWindow, ...], Optional[str]]:
    if path is None:
        return (), None
    if not path.is_file():
        raise HalalSpot5mSchemaError(f"EVENT_LEDGER_NOT_FOUND:{path}")
    raw = path.read_bytes()
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise HalalSpot5mSchemaError("EVENT_LEDGER_JSON_INVALID") from exc
    if payload.get("schema_version") != "1.0.0" or not isinstance(payload.get("records"), list):
        raise HalalSpot5mSchemaError("EVENT_LEDGER_SCHEMA_UNSUPPORTED")
    events = []
    for record in payload["records"]:
        try:
            events.append(
                MaintenanceEventWindow(
                    event_id=record["event_id"],
                    start_utc=_parse_utc_timestamp(record["event_start_utc"], field="event_start_utc"),
                    resume_utc=_parse_utc_timestamp(record["event_resume_utc"], field="event_resume_utc"),
                    venue=record["venue"],
                    product_scope=record["product_scope"],
                    decision_availability=record.get("event_information_availability", {}).get(
                        "decision_use", "RETROSPECTIVE_ONLY"
                    ),
                )
            )
        except (KeyError, TypeError) as exc:
            raise HalalSpot5mSchemaError("EVENT_LEDGER_RECORD_INVALID") from exc
    return tuple(events), hashlib.sha256(raw).hexdigest()


def _event_for_bar_open(
    bar_open: datetime, events: Sequence[MaintenanceEventWindow]
) -> Optional[MaintenanceEventWindow]:
    matches = [event for event in events if event.start_utc <= bar_open < event.resume_utc]
    if len(matches) > 1:
        raise HalalSpot5mSchemaError("OVERLAPPING_MAINTENANCE_EVENT_WINDOWS")
    return matches[0] if matches else None


def load_halal_spot_5m_archives(
    archive_paths: Sequence[str | Path],
    *,
    symbol: str,
    timeline_id: Optional[str] = None,
    event_ledger_path: Optional[str | Path] = None,
) -> HalalSpot5mDataset:
    """Load one symbol's ordered monthly archive sequence into canonical S1 facts.

    Source timestamps are Binance bar-open instants. InformationKey timestamps
    are the corresponding completed-bar instants (bar-open + 5 minutes).
    Rows are never sorted, deduplicated, forward-filled, or repaired.
    """
    if not isinstance(symbol, str) or not _SYMBOL_RE.fullmatch(symbol):
        raise HalalSpot5mSchemaError(f"SYMBOL_INVALID:{symbol!r}")
    if not archive_paths:
        raise HalalSpot5mSchemaError("NO_ARCHIVE_PATHS")
    paths = tuple(Path(p) for p in archive_paths)
    months = tuple(p.name.removesuffix(".csv.gz") for p in paths)
    if any(not p.is_file() for p in paths):
        missing = [str(p) for p in paths if not p.is_file()]
        raise HalalSpot5mCoverageError(f"ARCHIVE_FILE_MISSING:{missing}")
    if tuple(sorted(months)) != months or len(set(months)) != len(months):
        raise HalalSpot5mCoverageError("ARCHIVE_MONTHS_MUST_BE_UNIQUE_AND_ASCENDING")
    for month in months:
        _month_bounds(month)
    for left, right in zip(months, months[1:]):
        if _next_month(left) != right:
            raise HalalSpot5mCoverageError(f"ARCHIVE_MONTH_SEQUENCE_GAP:{left}->{right}")

    first_start, _ = _month_bounds(months[0])
    _, last_end = _month_bounds(months[-1])
    first_close = first_start + INTERVAL
    expected_close_index = pd.date_range(
        start=pd.Timestamp(first_close),
        end=pd.Timestamp(last_end),
        freq="5min",
    )
    if expected_close_index.has_duplicates or not expected_close_index.is_monotonic_increasing:
        raise HalalSpot5mCoverageError("EXPECTED_CLOSE_GRID_INVALID")

    timeline = timeline_id or f"BINANCE_SPOT_{symbol}_5M_UTC_CLOSE_FROM_{first_start:%Y%m%d}"
    adapter = TimeIndexedTimelineAdapter(timeline_id=timeline)
    expected_keys = adapter.keys_for_index(
        expected_close_index,
        InformationPhase.COMPLETED_ROW_AVAILABLE,
    )
    declared_grid = DeclaredGrid(
        cadence_contract_identity=f"BINANCE_SPOT_5M_UTC_CLOSE:{symbol}:V1",
        expected_keys=expected_keys,
    )

    file_provenance = []
    for month, path in zip(months, paths):
        if path.parent.name != f"{symbol}_5m":
            raise HalalSpot5mSchemaError(
                f"SYMBOL_DIRECTORY_MISMATCH:{path.parent.name}:{symbol}"
            )
        file_provenance.append(
            HalalSpot5mFileProvenance(
                month=month,
                path=path.as_posix(),
                compressed_sha256=_sha256_file(path),
                row_count=0,
            )
        )
    manifest_text = "\n".join(
        f"{symbol}|5m|{item.month}|{item.compressed_sha256}"
        for item in file_provenance
    )
    dataset_digest = hashlib.sha256(
        (SOURCE_SCHEMA_IDENTITY.schema_domain + "|" +
         SOURCE_SCHEMA_IDENTITY.schema_version + "|" + manifest_text).encode("utf-8")
    ).hexdigest()
    dataset_identity = f"sha256:{dataset_digest}"

    events, event_ledger_identity = _load_maintenance_events(
        Path(event_ledger_path) if event_ledger_path is not None else None
    )

    observations: list[HalalSpot5mBarObservation] = []
    observed_positions: set[int] = set()
    previous_open: Optional[datetime] = None
    file_row_counts: dict[str, int] = {month: 0 for month in months}

    for month, path, provenance in zip(months, paths, file_provenance):
        month_start, month_end = _month_bounds(month)
        try:
            with gzip.open(path, "rt", encoding="utf-8", newline="") as stream:
                reader = csv.DictReader(stream)
                header = tuple(reader.fieldnames or ())
                if header != REQUIRED_COLUMNS:
                    raise HalalSpot5mSchemaError(
                        f"CSV_HEADER_MISMATCH:{path.name}:{header!r}"
                    )
                for row_number, row in enumerate(reader, start=2):
                    if None in row or any(row.get(column) is None for column in REQUIRED_COLUMNS):
                        raise HalalSpot5mSchemaError(
                            f"CSV_ROW_FIELD_COUNT:{path.name}:{row_number}"
                        )
                    bar_open = _parse_utc_timestamp(row["Datetime"], field=f"{path.name}:{row_number}")
                    if not (month_start <= bar_open < month_end):
                        raise HalalSpot5mSchemaError(
                            f"BAR_OUTSIDE_MONTH:{path.name}:{row_number}:{bar_open.isoformat()}"
                        )
                    if bar_open.second != 0 or bar_open.microsecond != 0 or bar_open.minute % 5 != 0:
                        raise HalalSpot5mSchemaError(
                            f"BAR_OPEN_NOT_5M_ALIGNED:{path.name}:{row_number}"
                        )
                    if previous_open is not None:
                        if bar_open == previous_open:
                            raise HalalSpot5mCoverageError(
                                f"DUPLICATE_BAR_OPEN:{path.name}:{row_number}"
                            )
                        if bar_open < previous_open:
                            raise HalalSpot5mCoverageError(
                                f"OUT_OF_ORDER_BAR_OPEN:{path.name}:{row_number}"
                            )
                    previous_open = bar_open

                    try:
                        open_price, high, low, close, volume = (
                            float(row[column])
                            for column in ("Open", "High", "Low", "Close", "Volume")
                        )
                    except (ValueError, TypeError, OverflowError) as exc:
                        raise HalalSpot5mSchemaError(
                            f"OHLCV_NUMERIC_INVALID:{path.name}:{row_number}"
                        ) from exc
                    values = (open_price, high, low, close, volume)
                    if not all(math.isfinite(value) for value in values):
                        raise HalalSpot5mSchemaError(
                            f"OHLCV_NONFINITE:{path.name}:{row_number}"
                        )
                    if min(open_price, high, low, close) <= 0 or volume < 0:
                        raise HalalSpot5mSchemaError(
                            f"OHLCV_DOMAIN_INVALID:{path.name}:{row_number}"
                        )
                    if high < max(open_price, close, low) or low > min(open_price, close, high):
                        raise HalalSpot5mSchemaError(
                            f"OHLC_ENVELOPE_INVALID:{path.name}:{row_number}"
                        )

                    close_time = bar_open + INTERVAL
                    close_timestamp = pd.Timestamp(close_time)
                    delta_seconds = int((close_time - first_close).total_seconds())
                    position, remainder = divmod(delta_seconds, 300)
                    if (
                        remainder != 0
                        or position < 0
                        or position >= len(expected_close_index)
                        or expected_close_index[position] != close_timestamp
                    ):
                        raise HalalSpot5mCoverageError(
                            f"BAR_CLOSE_NOT_ON_EXPECTED_GRID:{path.name}:{row_number}"
                        )
                    key = expected_keys[position]
                    event = _event_for_bar_open(bar_open, events)
                    if volume > 0:
                        activity = MarketActivityState.TRADED
                    elif open_price == high == low == close:
                        activity = MarketActivityState.NO_TRADE_FLAT
                    else:
                        activity = MarketActivityState.UNRESOLVED_ZERO_VOLUME_PRICE_MOVEMENT

                    record_ref = (
                        f"{provenance.compressed_sha256}:{row_number}:"
                        f"{bar_open.isoformat()}"
                    )
                    fact = PublishedOhlcBarFact(
                        open_price=open_price,
                        high_price=high,
                        low_price=low,
                        close_price=close,
                        availability_key=key,
                        source_identity=SOURCE_SCHEMA_IDENTITY,
                        dataset_identity=dataset_identity,
                        published_bar_record_ref=record_ref,
                        information_batch=None,
                    )
                    observations.append(
                        HalalSpot5mBarObservation(
                            bar_open_time_utc=pd.Timestamp(bar_open),
                            availability_key=key,
                            published_fact=fact,
                            volume_base=volume,
                            activity_state=activity,
                            source_file_sha256=provenance.compressed_sha256,
                            source_row_number=row_number,
                            retrospective_event_id=event.event_id if event else None,
                            event_scope_conflict=bool(event and volume > 0),
                        )
                    )
                    observed_positions.add(int(position))
                    file_row_counts[month] += 1
        except (OSError, EOFError, gzip.BadGzipFile, UnicodeDecodeError) as exc:
            raise HalalSpot5mSchemaError(
                f"ARCHIVE_READ_ERROR:{path.name}:{type(exc).__name__}"
            ) from exc

    file_provenance = tuple(
        HalalSpot5mFileProvenance(
            month=item.month,
            path=item.path,
            compressed_sha256=item.compressed_sha256,
            row_count=file_row_counts[item.month],
        )
        for item in file_provenance
    )

    missing_slots: list[MissingMarketSlot] = []
    if observed_positions:
        first_observed = min(observed_positions)
        last_observed = max(observed_positions)
    else:
        first_observed = None
        last_observed = None

    for position, key in enumerate(expected_keys):
        if position in observed_positions:
            continue
        close_time = expected_close_index[position].to_pydatetime()
        bar_open = close_time - INTERVAL
        event = _event_for_bar_open(bar_open, events)
        if event is not None:
            classification = MissingSlotClassification.POST_HOC_EVENT_ALIGNMENT
        elif first_observed is None or position < first_observed:
            classification = MissingSlotClassification.DATASET_HEAD_NOT_PRESENT
        elif position > last_observed:
            classification = MissingSlotClassification.DATASET_TAIL_NOT_PRESENT
        else:
            classification = MissingSlotClassification.UNEXPLAINED_INTERNAL_GAP
        missing_slots.append(
            MissingMarketSlot(
                bar_open_time_utc=pd.Timestamp(bar_open),
                availability_key=key,
                classification=classification,
                retrospective_event_id=event.event_id if event else None,
            )
        )

    missing_classes = {slot.classification for slot in missing_slots}
    if not missing_slots:
        coverage_status = "COMPLETE"
    elif MissingSlotClassification.UNEXPLAINED_INTERNAL_GAP in missing_classes:
        coverage_status = "UNEXPLAINED_INTERNAL_GAPS"
    elif (
        MissingSlotClassification.POST_HOC_EVENT_ALIGNMENT in missing_classes
        and (
            MissingSlotClassification.DATASET_TAIL_NOT_PRESENT in missing_classes
            or MissingSlotClassification.DATASET_HEAD_NOT_PRESENT in missing_classes
        )
    ):
        coverage_status = "EVENT_ALIGNED_GAPS_AND_PARTIAL_COVERAGE"
    elif MissingSlotClassification.POST_HOC_EVENT_ALIGNMENT in missing_classes:
        coverage_status = "EVENT_ALIGNED_GAPS"
    elif (
        MissingSlotClassification.DATASET_TAIL_NOT_PRESENT in missing_classes
        or MissingSlotClassification.DATASET_HEAD_NOT_PRESENT in missing_classes
    ):
        coverage_status = "PARTIAL_COVERAGE"
    else:
        coverage_status = "INCOMPLETE"

    return HalalSpot5mDataset(
        symbol=symbol,
        timeline_id=timeline,
        dataset_identity=dataset_identity,
        source_identity=SOURCE_SCHEMA_IDENTITY,
        expected_close_index=expected_close_index,
        declared_grid=declared_grid,
        observations=tuple(observations),
        missing_slots=tuple(missing_slots),
        source_files=file_provenance,
        event_ledger_identity=event_ledger_identity,
        maintenance_events=events,
        coverage_status=coverage_status,
    )
