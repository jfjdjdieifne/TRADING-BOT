"""Separate school-specific interpretations over shared raw observations."""
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime
from typing import Iterable

from .evidence_graph import EvidenceClaim, SupportState
from .observations import SwingSequence, VolumeEffort
from .range_interpretations import RangeInteraction


@dataclass(frozen=True)
class SchoolView:
    school: str
    statement: str
    state: SupportState
    evidence_ids: tuple[str, ...]
    counter_evidence_ids: tuple[str, ...] = ()
    conditions_required: tuple[str, ...] = ()


def price_action_view(sequence: SwingSequence) -> SchoolView:
    if sequence.combined_sequence=="UP_SEQUENCE":
        return SchoolView(
            "PRICE_ACTION",
            "The latest two confirmed swing highs and lows both advanced.",
            SupportState.SUPPORTED if sequence.evidence_ids else SupportState.UNSUPPORTED,sequence.evidence_ids,
        )
    if sequence.combined_sequence=="DOWN_SEQUENCE":
        return SchoolView(
            "PRICE_ACTION",
            "The latest two confirmed swing highs and lows both declined.",
            SupportState.SUPPORTED,sequence.evidence_ids,
        )
    if sequence.combined_sequence=="PARTIAL":
        return SchoolView(
            "PRICE_ACTION",
            "Only one side of the swing sequence has two confirmed pivots; direction is incomplete.",
            SupportState.CONTESTED,sequence.evidence_ids,
            conditions_required=("Wait for the missing high/low pivot sequence.",),
        )
    if sequence.combined_sequence=="MIXED_OR_BALANCED":
        return SchoolView(
            "PRICE_ACTION",
            "Confirmed swing highs and lows do not form a consistent directional sequence.",
            SupportState.CONTESTED,sequence.evidence_ids,
        )
    return SchoolView(
        "PRICE_ACTION","Insufficient confirmed swing evidence.",
        SupportState.UNSUPPORTED,sequence.evidence_ids,
        conditions_required=("Obtain more confirmed pivots.",),
    )


def wyckoff_range_view(
    interaction: RangeInteraction,
    evidence_ids: Iterable[str],
) -> SchoolView:
    refs=tuple(evidence_ids)
    if interaction.wyckoff_like_candidate=="SPRING_LIKE_CANDIDATE":
        return SchoolView(
            "WYCKOFF",
            "A lower range-boundary wick excursion reclaimed the range; spring-like candidate only.",
            SupportState.SUPPORTED if refs else SupportState.UNSUPPORTED,refs,
            conditions_required=("Require subsequent hold/retest and follow-through before calling a confirmed spring.",),
        )
    if interaction.wyckoff_like_candidate=="UPTHRUST_LIKE_CANDIDATE":
        return SchoolView(
            "WYCKOFF",
            "An upper range-boundary wick excursion closed back inside; upthrust-like candidate only.",
            SupportState.SUPPORTED if refs else SupportState.UNSUPPORTED,refs,
            conditions_required=("Require subsequent rejection/follow-through before calling a confirmed upthrust.",),
        )
    return SchoolView(
        "WYCKOFF","No spring-like or upthrust-like range rejection is present on this bar.",
        SupportState.UNSUPPORTED,refs,
    )


def auction_view(
    interaction: RangeInteraction,
    evidence_ids: Iterable[str],
) -> SchoolView:
    refs=tuple(evidence_ids)
    return SchoolView(
        "AUCTION",
        interaction.auction_description.replace("_"," ").lower(),
        SupportState.SUPPORTED if refs else SupportState.UNSUPPORTED,refs,
        conditions_required=(
            ("Require later bars to establish acceptance outside the range."
             if interaction.auction_description=="CLOSE_OUTSIDE_RANGE_CANDIDATE"
             else "No follow-through requirement for this descriptive location observation."),
        ),
    )


def volume_spread_view(effort: VolumeEffort, evidence_ids: Iterable[str]) -> SchoolView:
    refs=tuple(evidence_ids)
    statement=(
        f"Volume={effort.volume:g}; same-slot median={effort.prior_same_slot_median}; "
        f"relative volume={effort.relative_volume}; percentile={effort.prior_same_slot_percentile}; "
        f"spread/ATR={effort.spread_atr}; body/range={effort.body_fraction}."
    )
    return SchoolView(
        "VOLUME_SPREAD",statement,
        SupportState.SUPPORTED if refs else SupportState.UNSUPPORTED,refs,
        conditions_required=("Interpret effort versus result in its location and subsequent price response; no single ratio is a signal.",),
    )


def smt_view(comparison: dict[str, object], evidence_ids: Iterable[str]) -> SchoolView:
    refs=tuple(evidence_ids)
    kind=str(comparison.get("kind",""))
    if kind=="BULLISH_SMT_CANDIDATE":
        statement="Primary market made a lower low while the aligned peer did not."
        state=SupportState.SUPPORTED if refs else SupportState.UNSUPPORTED
    elif kind=="BEARISH_SMT_CANDIDATE":
        statement="Primary market made a higher high while the aligned peer did not."
        state=SupportState.SUPPORTED if refs else SupportState.UNSUPPORTED
    else:
        statement="No SMT divergence candidate is present in the supplied aligned pivot pair."
        state=SupportState.UNSUPPORTED
    return SchoolView(
        "SMT",statement,state,refs,
        conditions_required=("Confirm both pivots are time-aligned, already knowable and drawn from a defensible peer relationship.",),
    )


def to_claim(view: SchoolView, claim_id: str, known_at: datetime) -> EvidenceClaim:
    return EvidenceClaim(
        claim_id=claim_id,school=view.school,statement=view.statement,
        state=view.state,evidence_ids=view.evidence_ids,
        counter_evidence_ids=view.counter_evidence_ids,known_at=known_at,
    )
