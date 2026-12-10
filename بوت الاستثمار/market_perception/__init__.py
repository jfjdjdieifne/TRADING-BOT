"""Causal, evidence-first market perception primitives for HALAL Spot."""

from .evidence_graph import (
    CausalRelation,
    DecisionState,
    EvidenceClaim,
    EvidenceEvent,
    EvidenceGraph,
    EvidenceSnapshot,
    MarketScenario,
    RelationKind,
    SupportState,
)

from .range_interpretations import (
    CoherentRange,
    RangeInteraction,
    observe_range_interaction,
)

from .observations import (
    CandleMetrics,
    ConfirmedPivot,
    PivotSide,
    SwingSequence,
    VolumeEffort,
    compare_smt_highs,
    compare_smt_lows,
    measure_candle,
    measure_volume_effort,
    read_swing_sequence,
)

__all__ = [
    "CausalRelation", "DecisionState", "EvidenceClaim", "EvidenceEvent",
    "EvidenceGraph", "EvidenceSnapshot", "MarketScenario",
    "RelationKind", "SupportState",
    "CandleMetrics", "ConfirmedPivot", "PivotSide", "SwingSequence",
    "VolumeEffort", "compare_smt_highs", "compare_smt_lows",
    "measure_candle", "measure_volume_effort", "read_swing_sequence",
    "CoherentRange", "RangeInteraction", "observe_range_interaction",
]
