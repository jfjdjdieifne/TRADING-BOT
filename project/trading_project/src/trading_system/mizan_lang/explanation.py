"""Deterministic explanations built only from the actual evaluation trace."""
from __future__ import annotations
from dataclasses import dataclass
from .logic import Truth
from .runtime import ConceptEvaluation

@dataclass(frozen=True)
class Explanation:
    concept_name: str
    state: str
    lines: tuple[str, ...]
    def render(self) -> str:
        return "\n".join(self.lines)

def build_explanation(evaluation: ConceptEvaluation) -> Explanation:
    e = evaluation
    lines: list[str] = [f"Concept {e.concept_name} v{e.concept_version} "
                        f"@ position {e.decision_position} ({e.symbol})"]
    for r in e.rule_results:
        ev = ", ".join(r.used_evidence) or "none"
        lines.append(f"Rule '{r.name}' evaluated {r.truth.value} "
                     f"using evidence: {ev}.")
    if e.supporting_evidence:
        lines.append("Supporting evidence: " + ", ".join(e.supporting_evidence) + ".")
    if e.contradictory_evidence:
        lines.append("Contradictory evidence: "
                     + ", ".join(e.contradictory_evidence) + ".")
    if e.conflicted_evidence:
        lines.append("Conflicted evidence (kept explicit): "
                     + ", ".join(e.conflicted_evidence) + ".")
    if e.unknown_evidence:
        lines.append("Unknown evidence: " + ", ".join(e.unknown_evidence) + ".")
    if e.unavailable_evidence:
        lines.append("Unavailable evidence: "
                     + ", ".join(e.unavailable_evidence) + ".")
    if e.unknown_condition_triggered:
        lines.append("An UNKNOWN_IF condition triggered; required context is "
                     "unknown, so no firmer interpretation is manufactured.")
    lines.append(f"Final epistemic state: {e.state.value}. This is a "
                 "descriptive interpretation state, not a prediction, "
                 "probability, score, or trading signal.")
    return Explanation(e.concept_name, e.state.value, tuple(lines))
