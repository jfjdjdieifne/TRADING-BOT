"""Future semantic-authoring boundary.

V0.1 does NOT convert arbitrary prose into executable logic. A draft is
validated structurally; unresolved operational ambiguities are reported,
never silently resolved. No external/LLM API is used.
"""
from __future__ import annotations
from dataclasses import dataclass, field

@dataclass(frozen=True)
class ConceptDraft:
    name: str = ""
    natural_language_description: str = ""
    declared_inputs: tuple[str, ...] = ()
    proposed_relationships: tuple[tuple[str, str, str], ...] = ()
    proposed_rules: tuple[tuple[str, str], ...] = ()
    unresolved_questions: tuple[str, ...] = ()

@dataclass(frozen=True)
class DraftValidationResult:
    ok: bool
    missing_definitions: tuple[str, ...] = ()
    unresolved_ambiguities: tuple[str, ...] = ()
    notes: tuple[str, ...] = ()

def validate_concept_draft(draft: ConceptDraft) -> DraftValidationResult:
    missing: list[str] = []; amb: list[str] = []; notes: list[str] = []
    if not draft.name:
        missing.append("concept name is missing")
    if not draft.natural_language_description.strip():
        missing.append("natural-language description is missing")
    if not draft.declared_inputs:
        missing.append("no declared inputs: prose alone is not executable")
    if not draft.proposed_rules:
        missing.append("no proposed rules: nothing operational to compile")
    inputs = set(draft.declared_inputs)
    for left, _rel, right in draft.proposed_relationships:
        for side in (left, right):
            if side not in inputs:
                amb.append(f"relationship operand {side!r} has no declared input")
    rule_names = [n for n, _ in draft.proposed_rules]
    if len(rule_names) != len(set(rule_names)):
        amb.append("duplicate proposed rule names")
    for name, prose in draft.proposed_rules:
        if not prose.strip():
            amb.append(f"rule {name!r} has no proposed operational meaning")
    amb.extend(draft.unresolved_questions)
    notes.append("Drafts are not executable MIZAN source. Each proposed rule "
                 "still needs an operational definition over declared inputs "
                 "before it can be written as .mzn and compiled.")
    ok = not missing and not amb
    return DraftValidationResult(ok=ok, missing_definitions=tuple(missing),
                                 unresolved_ambiguities=tuple(amb),
                                 notes=tuple(notes))
