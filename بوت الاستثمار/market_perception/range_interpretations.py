"""Threshold-free range, Wyckoff-like and auction-location observations."""
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime, timedelta


@dataclass(frozen=True)
class CoherentRange:
    range_id: str
    symbol: str
    timeframe: str
    low_pivot_id: str
    high_pivot_id: str
    low_pivot_known_at: datetime
    high_pivot_known_at: datetime
    range_low: float
    range_high: float
    pairing_method: str
    pairing_evidence_ids: tuple[str, ...]
    formed_at: datetime
    known_at: datetime

    def __post_init__(self):
        for name in ("low_pivot_known_at","high_pivot_known_at","formed_at","known_at"):
            value=getattr(self,name)
            if value.tzinfo is None or value.utcoffset() is None or value.utcoffset()!=timedelta(0):
                raise ValueError(f"{name} must be timezone-aware UTC")
        if self.formed_at < max(self.low_pivot_known_at,self.high_pivot_known_at):
            raise ValueError("range cannot form before both anchor pivots are knowable")
        if self.known_at < self.formed_at:
            raise ValueError("range cannot be known before it forms")
        if self.range_low >= self.range_high:
            raise ValueError("coherent range low must be below high")
        if not self.low_pivot_id or not self.high_pivot_id:
            raise ValueError("range requires two explicit pivot anchors")
        if not self.pairing_method or not self.pairing_evidence_ids:
            raise ValueError("range requires an explicit, evidence-backed anchor pairing method")


@dataclass(frozen=True)
class RangeInteraction:
    range_id: str
    observation: str
    close_location_in_range: float | None
    excursion_below: float
    excursion_above: float
    lower_boundary_reclaimed: bool
    upper_boundary_rejected: bool
    wyckoff_like_candidate: str | None
    auction_description: str
    requires_follow_through: bool


def observe_range_interaction(
    range_context: CoherentRange,
    occurred_at: datetime,
    known_at: datetime,
    open_: float,
    high: float,
    low: float,
    close: float,
) -> RangeInteraction:
    """Describe a single bar relative to a previously knowable coherent range."""
    for name,value in (("occurred_at",occurred_at),("known_at",known_at)):
        if value.tzinfo is None or value.utcoffset() is None or value.utcoffset()!=timedelta(0):
            raise ValueError(f"{name} must be timezone-aware UTC")
    if known_at < occurred_at:
        raise ValueError("bar cannot be known before it occurs")
    if range_context.known_at > occurred_at:
        raise ValueError("range anchors were not knowable when this bar occurred")
    if high < low or high < max(open_,close) or low > min(open_,close):
        raise ValueError("invalid OHLC geometry")

    width=range_context.range_high-range_context.range_low
    location=(close-range_context.range_low)/width
    below=max(0.0,range_context.range_low-low)
    above=max(0.0,high-range_context.range_high)
    lower_reclaim=low<range_context.range_low and close>range_context.range_low
    upper_reject=high>range_context.range_high and close<range_context.range_high

    if lower_reclaim:
        observation="LOWER_BOUNDARY_WICK_RECLAIM"
        wyckoff="SPRING_LIKE_CANDIDATE"
        auction="LOWER_BOUNDARY_REJECTION_CANDIDATE"
    elif upper_reject:
        observation="UPPER_BOUNDARY_WICK_REJECTION"
        wyckoff="UPTHRUST_LIKE_CANDIDATE"
        auction="UPPER_BOUNDARY_REJECTION_CANDIDATE"
    elif close>range_context.range_high:
        observation="CLOSE_ABOVE_RANGE"
        wyckoff=None
        auction="CLOSE_OUTSIDE_RANGE_CANDIDATE"
    elif close<range_context.range_low:
        observation="CLOSE_BELOW_RANGE"
        wyckoff=None
        auction="CLOSE_OUTSIDE_RANGE_CANDIDATE"
    else:
        observation="RANGE_ROTATION"
        wyckoff=None
        auction="INSIDE_RANGE_ROTATION"

    return RangeInteraction(
        range_id=range_context.range_id,observation=observation,
        close_location_in_range=location,excursion_below=below,
        excursion_above=above,lower_boundary_reclaimed=lower_reclaim,
        upper_boundary_rejected=upper_reject,
        wyckoff_like_candidate=wyckoff,auction_description=auction,
        requires_follow_through=wyckoff is not None or "OUTSIDE" in auction,
    )
