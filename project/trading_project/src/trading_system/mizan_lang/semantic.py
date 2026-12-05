"""Semantic validation. Returns structured diagnostics; never executes."""
from __future__ import annotations
import re
from dataclasses import dataclass
from .ast_nodes import ProgramNode

_VERSION_RE = re.compile(r"^\d+\.\d+$")
SUPPORTED_RELATIONS = frozenset({"RELEVANT_TO"})

@dataclass(frozen=True)
class Diagnostic:
    code: str
    message: str
    location: str = ""

@dataclass(frozen=True)
class SemanticValidationResult:
    ok: bool
    errors: tuple[Diagnostic, ...] = ()
    warnings: tuple[Diagnostic, ...] = ()

def validate_program(program: ProgramNode) -> SemanticValidationResult:
    errors: list[Diagnostic] = []
    def err(code, msg, node=None):
        loc = ""
        if node is not None and getattr(node, "location", None) is not None:
            loc = str(node.location)
        errors.append(Diagnostic(code, msg, loc))
    if program.language != "MIZAN":
        err("BAD_LANGUAGE", f"unsupported language {program.language!r}", program)
    if not _VERSION_RE.match(program.version or ""):
        err("BAD_VERSION", f"invalid language version {program.version!r}", program)
    seen_concepts: set[str] = set()
    for concept in program.concepts:
        if concept.name in seen_concepts:
            err("DUP_CONCEPT", f"duplicate concept {concept.name!r}", concept)
        seen_concepts.add(concept.name)
        if not _VERSION_RE.match(concept.version or ""):
            err("BAD_VERSION", f"invalid concept version {concept.version!r}", concept)
        inputs: set[str] = set()
        for inp in concept.inputs:
            if inp.name in inputs:
                err("DUP_INPUT", f"duplicate input {inp.name!r} in {concept.name}", inp)
            inputs.add(inp.name)
        rule_names: set[str] = set()
        for rule in concept.rules:
            if rule.name in rule_names:
                err("DUP_RULE", f"duplicate rule {rule.name!r} in {concept.name}", rule)
            rule_names.add(rule.name)
            if rule.name in inputs:
                err("NAME_COLLISION", f"rule {rule.name!r} collides with an input", rule)
        declared = inputs | rule_names
        for rel in concept.relationships:
            if rel.relation not in SUPPORTED_RELATIONS:
                err("BAD_RELATION", f"unsupported relation {rel.relation!r}", rel)
            for side in (rel.left, rel.right):
                if side not in inputs:
                    err("BAD_RELATION_OPERAND",
                        f"relationship operand {side!r} is not a declared input", rel)
        graph: dict[str, set[str]] = {}
        for rule in concept.rules:
            deps: set[str] = set()
            for ident in rule.expression.identifiers():
                if ident not in declared:
                    err("UNDEFINED_IDENT",
                        f"rule {rule.name!r} references undefined identifier {ident!r}", rule)
                elif ident in rule_names:
                    deps.add(ident)
            graph[rule.name] = deps
        for uc in concept.unknown_conditions:
            for ident in uc.expression.identifiers():
                if ident not in declared:
                    err("UNDEFINED_IDENT",
                        f"UNKNOWN_IF references undefined identifier {ident!r}", uc)
        WHITE, GREY, BLACK = 0, 1, 2
        color = {n: WHITE for n in graph}
        def dfs(n: str, path: list[str]):
            color[n] = GREY
            for m in graph.get(n, ()):
                if color.get(m) == GREY:
                    err("RULE_CYCLE",
                        f"cyclic rule dependency: {' -> '.join(path + [n, m])}", concept)
                elif color.get(m) == WHITE:
                    dfs(m, path + [n])
            color[n] = BLACK
        for n in graph:
            if color[n] == WHITE:
                dfs(n, [])
    return SemanticValidationResult(ok=not errors, errors=tuple(errors))
