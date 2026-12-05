LANGUAGE MIZAN VERSION "0.1"
CONCEPT bullish_displacement VERSION "0.1" {
    DESCRIPTION """
    A bullish displacement is a meaningful directional price movement
    evaluated relative to preceding behavior and the current market context.
    Candle size alone is insufficient.
    Structural impact, directional progress, continuation evidence,
    imbalance, and contradictory evidence must be considered.
    """
    INPUT directional_progress
    INPUT structural_impact
    INPUT initiative_evidence
    INPUT imbalance_evidence
    INPUT rapid_reversal
    INPUT context_available
    RELATION directional_progress RELEVANT_TO structural_impact
    RULE candidate:
        WHEN directional_progress
        AND structural_impact
    RULE strengthened:
        WHEN candidate
        AND initiative_evidence
        AND imbalance_evidence
    RULE contradicted:
        WHEN rapid_reversal
    UNKNOWN_IF context_available IS UNKNOWN
    EXPLAIN """
    Evaluate directional progress together with structural impact.
    Additional evidence may strengthen the interpretation.
    A rapid reversal is contradictory evidence.
    """
}
