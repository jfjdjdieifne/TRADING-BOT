"""Threshold-free candle, swing-sequence and cross-market observations.

These functions report measurable facts. They do not decide that a pattern is
tradable, and they do not turn a continuous measurement into an arbitrary
binary score.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Iterable, Sequence


class PivotSide(str, Enum):
    HIGH = "HIGH"
    LOW = "LOW"


@dataclass(frozen=True)
class CandleMetrics:
    body: float
    range: float
    upper_wick: float
    lower_wick: float
    body_fraction: float | None
    upper_wick_fraction: float | None
    lower_wick_fraction: float | None
    close_location: float | None
    range_atr: float | None
    volume_multiple: float | None
    inside_bar: bool | None
    outside_bar: bool | None
    bullish_engulfing: bool | None
    bearish_engulfing: bool | None


@dataclass(frozen=True)
class ConfirmedPivot:
    pivot_id: str
    side: PivotSide
    price: float
    pivot_time: datetime
    known_at: datetime

    def __post_init__(self) -> None:
        for name in ("pivot_time","known_at"):
            value=getattr(self,name)
            if value.tzinfo is None or value.utcoffset() is None or value.utcoffset()!=timedelta(0):
                raise ValueError(f"{name} must be timezone-aware UTC")
        if self.known_at < self.pivot_time:
            raise ValueError("a pivot cannot be known before it occurs")


@dataclass(frozen=True)
class SwingSequence:
    high_sequence: str
    low_sequence: str
    combined_sequence: str
    previous_high: float | None
    latest_high: float | None
    previous_low: float | None
    latest_low: float | None
    evidence_ids: tuple[str, ...]


@dataclass(frozen=True)
class VolumeEffort:
    volume: float
    prior_same_slot_count: int
    prior_same_slot_median: float | None
    relative_volume: float | None
    prior_same_slot_percentile: float | None
    spread_atr: float | None
    body_fraction: float | None


def measure_candle(
    open_: float,
    high: float,
    low: float,
    close: float,
    volume: float,
    atr: float | None = None,
    prior_open: float | None = None,
    prior_high: float | None = None,
    prior_low: float | None = None,
    prior_close: float | None = None,
    prior_volume_baseline: float | None = None,
) -> CandleMetrics:
    """Return exact OHLC geometry and optional normalized descriptors."""
    values=(open_,high,low,close,volume)
    if any(v is None for v in values):
        raise ValueError("OHLCV values are required")
    if high < low or high < max(open_,close) or low > min(open_,close):
        raise ValueError("invalid OHLC geometry")
    if volume < 0:
        raise ValueError("volume cannot be negative")
    span=float(high-low)
    body=float(abs(close-open_))
    upper=float(high-max(open_,close))
    lower=float(min(open_,close)-low)
    body_fraction=body/span if span>0 else None
    upper_fraction=upper/span if span>0 else None
    lower_fraction=lower/span if span>0 else None
    close_location=(close-low)/span if span>0 else None
    range_atr=span/atr if atr is not None and atr>0 else None
    volume_multiple=(volume/prior_volume_baseline
                     if prior_volume_baseline is not None and prior_volume_baseline>0
                     else None)

    has_prior=all(x is not None for x in
                  (prior_open,prior_high,prior_low,prior_close))
    inside=(high<prior_high and low>prior_low) if has_prior else None
    outside=(high>prior_high and low<prior_low) if has_prior else None
    bull_engulf=(
        prior_close<prior_open and close>open_ and
        open_<=prior_close and close>=prior_open
    ) if has_prior else None
    bear_engulf=(
        prior_close>prior_open and close<open_ and
        open_>=prior_close and close<=prior_open
    ) if has_prior else None
    return CandleMetrics(
        body=body,range=span,upper_wick=upper,lower_wick=lower,
        body_fraction=body_fraction,upper_wick_fraction=upper_fraction,
        lower_wick_fraction=lower_fraction,close_location=close_location,
        range_atr=range_atr,volume_multiple=volume_multiple,
        inside_bar=inside,outside_bar=outside,
        bullish_engulfing=bull_engulf,bearish_engulfing=bear_engulf,
    )


def measure_volume_effort(
    volume: float,
    prior_same_slot_volumes: Sequence[float],
    candle_range: float,
    atr: float | None,
    body: float,
) -> VolumeEffort:
    """Return effort/result measurements without an arbitrary RVOL cutoff."""
    prior=sorted(float(x) for x in prior_same_slot_volumes if x>=0)
    median=None
    relative=None
    percentile=None
    if prior:
        n=len(prior)
        median=(prior[(n-1)//2]+prior[n//2])/2
        if median>0:
            relative=float(volume/median)
        less=sum(1 for x in prior if x<volume)
        equal=sum(1 for x in prior if x==volume)
        percentile=float((less+0.5*equal)/n)
    spread_atr=(candle_range/atr if atr is not None and atr>0 else None)
    body_fraction=(body/candle_range if candle_range>0 else None)
    return VolumeEffort(
        volume=float(volume),prior_same_slot_count=len(prior),
        prior_same_slot_median=median,relative_volume=relative,
        prior_same_slot_percentile=percentile,spread_atr=spread_atr,
        body_fraction=body_fraction,
    )


def _sequence(prices: Sequence[float]) -> str:
    if len(prices)<2:
        return "INSUFFICIENT"
    if prices[-1]>prices[-2]:
        return "HIGHER"
    if prices[-1]<prices[-2]:
        return "LOWER"
    return "EQUAL"


def read_swing_sequence(
    pivots: Iterable[ConfirmedPivot],
    decision_time: datetime,
) -> SwingSequence:
    """Describe the latest two confirmed highs and lows known at decision time."""
    if decision_time.tzinfo is None or decision_time.utcoffset() is None or decision_time.utcoffset()!=timedelta(0):
        raise ValueError("decision_time must be timezone-aware UTC")
    highs=[];lows=[]
    for p in pivots:
        if p.known_at>decision_time:
            continue
        (highs if p.side==PivotSide.HIGH else lows).append(p)
    highs=sorted(highs,key=lambda p:(p.pivot_time,p.known_at))
    lows=sorted(lows,key=lambda p:(p.pivot_time,p.known_at))
    hs=[p.price for p in highs[-2:]]
    ls=[p.price for p in lows[-2:]]
    hseq=_sequence(hs);lseq=_sequence(ls)
    if hseq=="HIGHER" and lseq=="HIGHER":
        combined="UP_SEQUENCE"
    elif hseq=="LOWER" and lseq=="LOWER":
        combined="DOWN_SEQUENCE"
    elif hseq=="INSUFFICIENT" and lseq=="INSUFFICIENT":
        combined="INSUFFICIENT"
    elif hseq=="INSUFFICIENT" or lseq=="INSUFFICIENT":
        combined="PARTIAL"
    else:
        combined="MIXED_OR_BALANCED"
    evidence=tuple(p.pivot_id for p in highs[-2:]+lows[-2:])
    return SwingSequence(
        high_sequence=hseq,low_sequence=lseq,combined_sequence=combined,
        previous_high=hs[-2] if len(hs)>1 else None,
        latest_high=hs[-1] if hs else None,
        previous_low=ls[-2] if len(ls)>1 else None,
        latest_low=ls[-1] if ls else None,
        evidence_ids=evidence,
    )


def compare_smt_lows(
    primary_previous: float,
    primary_latest: float,
    peer_previous: float,
    peer_latest: float,
) -> dict[str, object]:
    """Return a bullish SMT candidate when one market makes a lower low and peer does not."""
    primary_lower=primary_latest<primary_previous
    peer_lower=peer_latest<peer_previous
    return {
        "kind":"BULLISH_SMT_CANDIDATE" if primary_lower and not peer_lower else "NO_BULLISH_SMT",
        "primary_made_lower_low":primary_lower,
        "peer_made_lower_low":peer_lower,
        "primary_previous_low":float(primary_previous),
        "primary_latest_low":float(primary_latest),
        "peer_previous_low":float(peer_previous),
        "peer_latest_low":float(peer_latest),
        "requires_aligned_confirmed_pivots":True,
    }


def compare_smt_highs(
    primary_previous: float,
    primary_latest: float,
    peer_previous: float,
    peer_latest: float,
) -> dict[str, object]:
    """Return a bearish SMT candidate when one market makes a higher high and peer does not."""
    primary_higher=primary_latest>primary_previous
    peer_higher=peer_latest>peer_previous
    return {
        "kind":"BEARISH_SMT_CANDIDATE" if primary_higher and not peer_higher else "NO_BEARISH_SMT",
        "primary_made_higher_high":primary_higher,
        "peer_made_higher_high":peer_higher,
        "primary_previous_high":float(primary_previous),
        "primary_latest_high":float(primary_latest),
        "peer_previous_high":float(peer_previous),
        "peer_latest_high":float(peer_latest),
        "requires_aligned_confirmed_pivots":True,
    }
