"""MIZAN runtime: executes compiled IR against an EvidenceContext.

Descriptive only. No scores, probabilities, signals, entries, or PnL.
No future evidence: contexts reject items available after the decision
position, and evaluation reads only the supplied immutable context.
"""
from __future__ import annotations
from dataclasses import dataclass
from enum import Enum
from .evidence import EvidenceContext, EvidenceStatus
from .errors import MizanInputError, MizanRuntimeError
from .ir import CompiledExpression, CompiledProgram, RuleIR
from .logic import Truth, tri_and, tri_not, tri_or

RUNTIME_VERSION = "0.1.0"

class EpistemicState(Enum):
    SUPPORTED = "SUPPORTED"; PARTIALLY_SUPPORTED = "PARTIALLY_SUPPORTED"
    CONTRADICTED = "CONTRADICTED"; MIXED = "MIXED"
    UNKNOWN = "UNKNOWN"; UNAVAILABLE = "UNAVAILABLE"

def _is_contradiction_rule(name: str) -> bool:
    return name == "contradicted" or name.startswith("contradict_")

@dataclass(frozen=True)
class RuleResult:
    name: str
    truth: Truth
    used_evidence: tuple[str, ...] = ()
    unknown_evidence: tuple[str, ...] = ()
    unavailable_evidence: tuple[str, ...] = ()
    conflicted_evidence: tuple[str, ...] = ()

@dataclass(frozen=True)
class ConceptEvaluation:
    concept_name: str
    concept_version: str
    decision_position: int
    symbol: str
    rule_results: tuple[RuleResult, ...]
    state: EpistemicState
    supporting_evidence: tuple[str, ...]
    contradictory_evidence: tuple[str, ...]
    unknown_evidence: tuple[str, ...]
    unavailable_evidence: tuple[str, ...]
    conflicted_evidence: tuple[str, ...]
    unknown_condition_triggered: bool
    explanation_trace: tuple[str, ...]
    runtime_version: str = RUNTIME_VERSION

class _Eval:
    def __init__(self, concept, context: EvidenceContext):
        self.concept = concept; self.context = context
        self.rule_truth: dict[str, Truth] = {}
        self.used: set[str] = set(); self.unknown: set[str] = set()
        self.unavailable: set[str] = set(); self.conflicted: set[str] = set()

    def ident_truth(self, name: str) -> Truth:
        if name in self.rule_truth:
            return self.rule_truth[name]
        item = self.context.get(name)
        if item is None:
            self.unavailable.add(name)
            return Truth.UNKNOWN
        self.used.add(name)
        if item.status is EvidenceStatus.AVAILABLE:
            if not isinstance(item.value, bool):
                raise MizanRuntimeError(
                    f"evidence {name!r} used logically must be boolean, "
                    f"got {type(item.value).__name__}")
            return Truth.TRUE if item.value else Truth.FALSE
        if item.status is EvidenceStatus.UNKNOWN:
            self.unknown.add(name); return Truth.UNKNOWN
        if item.status is EvidenceStatus.UNAVAILABLE:
            self.unavailable.add(name); return Truth.UNKNOWN
        self.conflicted.add(name); return Truth.UNKNOWN

    def expr(self, node: CompiledExpression) -> Truth:
        if node.kind == "IDENT":
            return self.ident_truth(node.name or "")
        if node.kind == "NOT":
            return tri_not(self.expr(node.children[0]))
        if node.kind == "AND":
            out = Truth.TRUE
            for c in node.children:
                out = tri_and(out, self.expr(c))
            return out
        if node.kind == "OR":
            out = Truth.FALSE
            for c in node.children:
                out = tri_or(out, self.expr(c))
            return out
        raise MizanRuntimeError(f"unsupported compiled operator {node.kind!r}")

    def unknown_condition(self, node: CompiledExpression) -> Truth:
        names = node.identifiers()
        statuses = []
        for n in names:
            item = self.context.get(n)
            if item is None:
                self.unavailable.add(n); statuses.append(None)
            else:
                self.used.add(n); statuses.append(item.status)
        if statuses and all(s is EvidenceStatus.UNKNOWN for s in statuses):
            return Truth.TRUE
        if any(s in (EvidenceStatus.AVAILABLE, EvidenceStatus.CONFLICTED)
               for s in statuses):
            return Truth.FALSE
        return Truth.UNKNOWN

def evaluate_concept(compiled_program: CompiledProgram, concept_name: str,
                     context: EvidenceContext) -> ConceptEvaluation:
    if not isinstance(context, EvidenceContext):
        raise MizanInputError("context must be an EvidenceContext")
    concept = compiled_program.concept(concept_name)
    if concept is None:
        raise MizanRuntimeError(f"unknown concept {concept_name!r}")
    ev = _Eval(concept, context)
    results: list[RuleResult] = []
    for rule in concept.rules:
        before_u, before_un, before_c = (set(ev.unknown), set(ev.unavailable),
                                         set(ev.conflicted))
        truth = ev.expr(rule.expression)
        ev.rule_truth[rule.name] = truth
        used_inputs = tuple(sorted({i for i in rule.expression.identifiers()
                                    if i not in ev.rule_truth or i == rule.name}
                                   & {inp.name for inp in concept.inputs}))
        results.append(RuleResult(
            name=rule.name, truth=truth, used_evidence=used_inputs,
            unknown_evidence=tuple(sorted(ev.unknown - before_u)),
            unavailable_evidence=tuple(sorted(ev.unavailable - before_un)),
            conflicted_evidence=tuple(sorted(ev.conflicted - before_c))))
    unknown_triggered = False
    for cond in concept.unknown_conditions:
        if ev.unknown_condition(cond) is Truth.TRUE:
            unknown_triggered = True
    support_rules = [r for r in results if not _is_contradiction_rule(r.name)]
    contra_rules = [r for r in results if _is_contradiction_rule(r.name)]
    t = sum(r.truth is Truth.TRUE for r in support_rules)
    f = sum(r.truth is Truth.FALSE for r in support_rules)
    u = sum(r.truth is Truth.UNKNOWN for r in support_rules)
    contra_true = any(r.truth is Truth.TRUE for r in contra_rules)
    supporting: set[str] = set(); contradictory: set[str] = set()
    for r in results:
        if _is_contradiction_rule(r.name):
            if r.truth is Truth.TRUE:
                contradictory.update(r.used_evidence)
        elif r.truth is Truth.TRUE:
            supporting.update(r.used_evidence)
        elif r.truth is Truth.FALSE:
            contradictory.update(r.used_evidence)
    if unknown_triggered:
        state = EpistemicState.UNKNOWN
    elif contra_true and t > 0:
        state = EpistemicState.MIXED
    elif contra_true:
        state = EpistemicState.CONTRADICTED
    elif ev.conflicted and t == 0 and f == 0:
        state = EpistemicState.MIXED
    elif t > 0 and u == 0 and f == 0:
        state = EpistemicState.SUPPORTED
    elif t > 0 and u > 0:
        state = EpistemicState.PARTIALLY_SUPPORTED
    elif t > 0 and f > 0:
        state = EpistemicState.MIXED
    elif u > 0 and ev.unavailable and not ev.unknown:
        state = EpistemicState.UNAVAILABLE
    elif u > 0:
        state = EpistemicState.UNKNOWN
    elif f > 0:
        state = EpistemicState.CONTRADICTED
    else:
        state = EpistemicState.UNKNOWN
    trace: list[str] = []
    for r in results:
        trace.append(f"rule {r.name} = {r.truth.value} "
                     f"(evidence: {', '.join(r.used_evidence) or 'none'})")
    if unknown_triggered:
        trace.append("UNKNOWN_IF condition triggered -> state UNKNOWN")
    trace.append(f"epistemic state = {state.value}")
    return ConceptEvaluation(
        concept_name=concept.name, concept_version=concept.version,
        decision_position=context.decision_position, symbol=context.symbol,
        rule_results=tuple(results), state=state,
        supporting_evidence=tuple(sorted(supporting)),
        contradictory_evidence=tuple(sorted(contradictory)),
        unknown_evidence=tuple(sorted(ev.unknown)),
        unavailable_evidence=tuple(sorted(ev.unavailable)),
        conflicted_evidence=tuple(sorted(ev.conflicted)),
        unknown_condition_triggered=unknown_triggered,
        explanation_trace=tuple(trace))
