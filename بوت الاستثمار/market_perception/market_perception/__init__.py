"""Causal market-perception foundation for HALAL SPOT.

This package stores factual observations separately from interpretations and
hypotheses. It is not a strategy and emits no trade signals.
"""

from .contracts import (
    ClaimClass,
    EvidenceRecord,
    InformationKey,
    OHLCVBar,
    PerceptionError,
)
from .causality import (
    CausalityError,
    validate_bar_sequence,
    visible_bars_as_of,
    visible_evidence_as_of,
)

__all__ = [
    "ClaimClass",
    "EvidenceRecord",
    "InformationKey",
    "OHLCVBar",
    "PerceptionError",
    "CausalityError",
    "validate_bar_sequence",
    "visible_bars_as_of",
    "visible_evidence_as_of",
]
