"""Causal visibility and sequence validation for perception inputs."""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Iterable, Sequence, Tuple

from .contracts import EvidenceRecord, OHLCVBar


class CausalityError(ValueError):
    """Raised when data ordering or information-time rules are violated."""


def validate_bar_sequence(bars: Sequence[OHLCVBar]) -> None:
    """Validate input order; never silently sort, deduplicate, or repair bars."""
    if not bars:
        return
    instrument = bars[0].instrument
    timeframe = bars[0].timeframe
    previous_end: datetime | None = None
    previous_available: datetime | None = None
    for index, bar in enumerate(bars):
        if bar.instrument != instrument or bar.timeframe != timeframe:
            raise CausalityError("one sequence must contain one instrument and timeframe")
        if previous_end is not None and bar.end_at <= previous_end:
            raise CausalityError(f"bar end times must be strictly increasing (index={index})")
        if previous_available is not None and bar.available_at < previous_available:
            raise CausalityError(f"availability times cannot move backwards (index={index})")
        previous_end = bar.end_at
        previous_available = bar.available_at


def visible_bars_as_of(
    bars: Sequence[OHLCVBar], as_of: datetime
) -> Tuple[OHLCVBar, ...]:
    """Return only bars available by as_of after validating source order."""
    if as_of.tzinfo is None or as_of.utcoffset() is None or as_of.utcoffset() != timedelta(0):
        raise CausalityError("as_of must be a timezone-aware UTC datetime")
    validate_bar_sequence(bars)
    return tuple(bar for bar in bars if bar.available_at <= as_of)


def visible_evidence_as_of(
    records: Iterable[EvidenceRecord], as_of: datetime
) -> Tuple[EvidenceRecord, ...]:
    """Project immutable evidence to an as-of view without future leakage."""
    if as_of.tzinfo is None or as_of.utcoffset() is None or as_of.utcoffset() != timedelta(0):
        raise CausalityError("as_of must be a timezone-aware UTC datetime")
    return tuple(record for record in records if record.available_at <= as_of)
