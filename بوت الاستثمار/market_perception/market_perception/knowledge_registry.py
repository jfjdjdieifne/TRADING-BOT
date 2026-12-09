"""Versioned ICT concept vocabulary; this is not a detector catalogue.

Concept entries intentionally distinguish source-review status from code
implementation status. A familiar term is not evidence that its definition
has been verified or that its pattern has predictive value.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Tuple


class SourceReview(str, Enum):
    UNREVIEWED = "UNREVIEWED"
    PRIMARY_PARTIAL = "PRIMARY_PARTIAL"
    PRIMARY_VERIFIED = "PRIMARY_VERIFIED"
    CONFLICTING_VARIANTS = "CONFLICTING_VARIANTS"


class ImplementationState(str, Enum):
    NOT_IMPLEMENTED = "NOT_IMPLEMENTED"
    RESEARCH_ONLY = "RESEARCH_ONLY"
    IMPLEMENTED_PENDING_AUDIT = "IMPLEMENTED_PENDING_AUDIT"
    AUDITED = "AUDITED"


@dataclass(frozen=True)
class ConceptEntry:
    concept_id: str
    canonical_name: str
    aliases: Tuple[str, ...]
    source_review: SourceReview = SourceReview.UNREVIEWED
    implementation_state: ImplementationState = ImplementationState.NOT_IMPLEMENTED
    source_refs: Tuple[str, ...] = ()
    unresolved_questions: Tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.concept_id.strip() or not self.canonical_name.strip():
            raise ValueError("concept_id and canonical_name are required")
        if len(set(self.aliases)) != len(self.aliases):
            raise ValueError("aliases must be unique")


# Seed vocabulary only. No entry below claims a canonical detector or edge.
_SEED = (
    ("LIQUIDITY_BSL", "Buy-Side Liquidity", ("BSL", "Buy Side Liquidity")),
    ("LIQUIDITY_SSL", "Sell-Side Liquidity", ("SSL", "Sell Side Liquidity")),
    ("EQUAL_HIGHS", "Equal / Relative Equal Highs", ("EQH", "Relative Equal Highs")),
    ("EQUAL_LOWS", "Equal / Relative Equal Lows", ("EQL", "Relative Equal Lows")),
    ("SWING_STRUCTURE", "Swing Structure", ("Swing High", "Swing Low")),
    ("MSS", "Market Structure Shift", ("MSS",)),
    ("BOS", "Break of Structure", ("BOS",)),
    ("CHOCH", "Change of Character", ("CHoCH",)),
    ("DISPLACEMENT", "Displacement", ("Displacement",)),
    ("FVG", "Fair Value Gap", ("FVG", "Imbalance")),
    ("IFVG", "Inverse Fair Value Gap", ("IFVG", "Inversion FVG")),
    ("BPR", "Balanced Price Range", ("BPR",)),
    ("ORDER_BLOCK", "Order Block", ("OB",)),
    ("BREAKER_BLOCK", "Breaker Block", ("BB",)),
    ("MITIGATION_BLOCK", "Mitigation Block", ("MB",)),
    ("DEALING_RANGE", "Dealing Range", ("Premium", "Discount", "Equilibrium")),
    ("OTE", "Optimal Trade Entry", ("OTE",)),
    ("SMT", "Smart Money Technique Divergence", ("SMT", "Intermarket Divergence")),
    ("KILL_ZONE", "Kill Zone", ("London Kill Zone", "New York Kill Zone")),
    ("JUDAS_SWING", "Judas Swing", ("Judas",)),
    ("SILVER_BULLET", "Silver Bullet", ("Silver Bullet",)),
    ("UNICORN", "Unicorn Model", ("Unicorn",)),
    ("TURTLE_SOUP", "Turtle Soup", ("Turtle Soup",)),
    ("LIQUIDITY_SWEEP", "Liquidity Sweep", ("Sweep",)),
    ("LIQUIDITY_RAID", "Liquidity Raid", ("Raid",)),
    ("RECLAIM", "Reclaim", ("Reclaim",)),
    ("INTERNAL_EXTERNAL_LIQUIDITY", "Internal / External Liquidity", ("Internal Liquidity", "External Liquidity")),
    ("LIQUIDITY_VOID", "Liquidity Void", ("LV",)),
)


CONCEPT_REGISTRY = tuple(
    ConceptEntry(concept_id=concept_id, canonical_name=name, aliases=aliases)
    for concept_id, name, aliases in _SEED
)


def get_concept(concept_id: str) -> ConceptEntry:
    for entry in CONCEPT_REGISTRY:
        if entry.concept_id == concept_id:
            return entry
    raise KeyError(concept_id)
