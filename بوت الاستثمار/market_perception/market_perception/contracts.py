"""Immutable, source-aware contracts for causal market observations.

The contracts deliberately do not define ICT detectors, thresholds, scores,
trade entries, or profitability claims. They define what the system is allowed
to say and when that information became available.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation
from enum import Enum
from typing import Optional, Tuple


class PerceptionError(ValueError):
    """Raised when an observation violates the public perception contract."""


class ClaimClass(str, Enum):
    OBSERVED_FACT = "OBSERVED_FACT"
    DERIVED_FACT = "DERIVED_FACT"
    INTERPRETATION = "INTERPRETATION"
    HYPOTHESIS = "HYPOTHESIS"
    UNAVAILABLE = "UNAVAILABLE"


def _aware_utc(value: datetime, field: str) -> None:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise PerceptionError(f"{field} must be a timezone-aware datetime")
    if value.utcoffset() != timedelta(0):
        raise PerceptionError(f"{field} must be expressed in UTC")


def _decimal(value: Decimal | int | float | str, field: str) -> Decimal:
    try:
        result = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise PerceptionError(f"{field} must be a finite decimal") from exc
    if not result.is_finite():
        raise PerceptionError(f"{field} must be finite")
    return result


@dataclass(frozen=True, order=True)
class InformationKey:
    """The instant at which a fact is legally available to the engine."""

    available_at: datetime
    sequence: int = 0

    def __post_init__(self) -> None:
        _aware_utc(self.available_at, "available_at")
        if not isinstance(self.sequence, int) or self.sequence < 0:
            raise PerceptionError("sequence must be a non-negative integer")


@dataclass(frozen=True)
class OHLCVBar:
    """A published OHLCV bar, not a reconstruction of its intrabar path."""

    instrument: str
    timeframe: str
    source: str
    start_at: datetime
    end_at: datetime
    available_at: datetime
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal

    def __post_init__(self) -> None:
        for name in ("instrument", "timeframe", "source"):
            if not getattr(self, name) or not getattr(self, name).strip():
                raise PerceptionError(f"{name} must be non-empty")
        for name in ("start_at", "end_at", "available_at"):
            _aware_utc(getattr(self, name), name)
        if not self.start_at < self.end_at:
            raise PerceptionError("start_at must be earlier than end_at")
        if self.available_at < self.end_at:
            raise PerceptionError("a completed OHLCV bar cannot be available before end_at")

        for name in ("open", "high", "low", "close", "volume"):
            object.__setattr__(self, name, _decimal(getattr(self, name), name))
        if min(self.open, self.high, self.low, self.close) <= 0:
            raise PerceptionError("OHLC prices must be positive")
        if self.volume < 0:
            raise PerceptionError("volume cannot be negative")
        if self.low > min(self.open, self.close):
            raise PerceptionError("low cannot exceed open or close")
        if self.high < max(self.open, self.close):
            raise PerceptionError("high cannot be below open or close")
        if self.low > self.high:
            raise PerceptionError("low cannot exceed high")

    @property
    def information_key(self) -> InformationKey:
        return InformationKey(self.available_at)


@dataclass(frozen=True)
class EvidenceRecord:
    """A traceable claim with an explicit epistemic class and availability."""

    evidence_id: str
    subject: str
    predicate: str
    value: str
    claim_class: ClaimClass
    observed_at: datetime
    available_at: datetime
    source_ids: Tuple[str, ...] = ()
    parent_evidence_ids: Tuple[str, ...] = ()
    limitations: Tuple[str, ...] = ()
    confidence: Optional[Decimal] = None

    def __post_init__(self) -> None:
        for name in ("evidence_id", "subject", "predicate", "value"):
            if not getattr(self, name) or not getattr(self, name).strip():
                raise PerceptionError(f"{name} must be non-empty")
        _aware_utc(self.observed_at, "observed_at")
        _aware_utc(self.available_at, "available_at")
        if self.available_at < self.observed_at:
            raise PerceptionError("available_at cannot precede observed_at")
        if not isinstance(self.claim_class, ClaimClass):
            raise PerceptionError("claim_class must be a ClaimClass value")
        for name in ("source_ids", "parent_evidence_ids", "limitations"):
            values = tuple(getattr(self, name))
            if any(not isinstance(item, str) or not item.strip() for item in values):
                raise PerceptionError(f"{name} must contain non-empty strings")
            if len(values) != len(set(values)):
                raise PerceptionError(f"{name} must not contain duplicates")
            object.__setattr__(self, name, values)
        if self.confidence is not None:
            confidence = _decimal(self.confidence, "confidence")
            if self.claim_class not in (ClaimClass.INTERPRETATION, ClaimClass.HYPOTHESIS):
                raise PerceptionError("confidence is reserved for interpretations and hypotheses")
            if not Decimal("0") <= confidence <= Decimal("1"):
                raise PerceptionError("confidence must be between 0 and 1")
            object.__setattr__(self, "confidence", confidence)
        if self.claim_class == ClaimClass.OBSERVED_FACT and not self.source_ids:
            raise PerceptionError("observed facts require at least one source_id")
        if self.evidence_id in self.parent_evidence_ids:
            raise PerceptionError("an evidence record cannot be its own parent")
        if self.claim_class == ClaimClass.UNAVAILABLE and not self.limitations:
            raise PerceptionError("unavailable evidence requires an explicit reason in limitations")
