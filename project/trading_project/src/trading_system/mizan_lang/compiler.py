"""AST -> IR compiler. Generic: closed operator registry, no eval/exec,
no hard-coded concept names, thresholds, or trading behaviour."""
from __future__ import annotations
from .ast_nodes import ExprKind, ExpressionNode, ProgramNode
from .errors import MizanCompileError
from .ir import (CompiledExpression, CompiledProgram, ConceptIR, InputIR,
                 RelationshipIR, RuleIR)
from .semantic import validate_program

_OPERATORS = frozenset({"IDENT", "AND", "OR", "NOT"})

def _compile_expr(node: ExpressionNode) -> CompiledExpression:
    kind = node.kind.value
    if kind not in _OPERATORS:
        raise MizanCompileError(f"unsupported operator {kind!r}")
    return CompiledExpression(kind=kind, name=node.name,
                              children=tuple(_compile_expr(c) for c in node.children))

def _topo_order(graph: dict[str, set[str]]) -> list[str]:
    order: list[str] = []; done: set[str] = set(); temp: set[str] = set()
    def visit(n: str):
        if n in done:
            return
        if n in temp:
            raise MizanCompileError(f"cyclic rule dependency at {n!r}")
        temp.add(n)
        for dep in sorted(graph.get(n, ())):
            visit(dep)
        temp.discard(n); done.add(n); order.append(n)
    for n in graph:
        visit(n)
    return order

def compile_program(program: ProgramNode) -> CompiledProgram:
    result = validate_program(program)
    if not result.ok:
        detail = "; ".join(f"[{d.code}] {d.message}" for d in result.errors)
        raise MizanCompileError(f"semantic validation failed: {detail}")
    concepts: list[ConceptIR] = []
    for concept in program.concepts:
        rule_names = {r.name for r in concept.rules}
        compiled = {r.name: _compile_expr(r.expression) for r in concept.rules}
        graph = {name: {i for i in expr.identifiers() if i in rule_names}
                 for name, expr in compiled.items()}
        order = _topo_order(graph)
        rules = tuple(RuleIR(name=n, expression=compiled[n],
                             depends_on=tuple(sorted(graph[n]))) for n in order)
        concepts.append(ConceptIR(
            name=concept.name, version=concept.version,
            description=concept.description.text if concept.description else None,
            inputs=tuple(InputIR(i.name) for i in concept.inputs),
            relationships=tuple(RelationshipIR(r.left, r.relation, r.right)
                                for r in concept.relationships),
            rules=rules,
            unknown_conditions=tuple(_compile_expr(uc.expression)
                                     for uc in concept.unknown_conditions),
            explanation_text=concept.explanation_text))
    return CompiledProgram(language=program.language, version=program.version,
                           concepts=tuple(concepts))
