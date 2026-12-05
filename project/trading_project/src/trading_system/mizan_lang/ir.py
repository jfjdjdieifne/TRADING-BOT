"""Intermediate representation: independent of Lark, deterministic, reusable."""
from __future__ import annotations
import hashlib, json
from dataclasses import dataclass
from .ast_nodes import ExpressionNode

@dataclass(frozen=True)
class CompiledExpression:
    kind: str
    name: str | None = None
    children: tuple["CompiledExpression", ...] = ()
    def identifiers(self) -> tuple[str, ...]:
        if self.kind == "IDENT":
            return (self.name,) if self.name else ()
        out: list[str] = []
        for c in self.children:
            out.extend(c.identifiers())
        return tuple(out)
    def to_dict(self) -> dict:
        return {"kind": self.kind, "name": self.name,
                "children": [c.to_dict() for c in self.children]}

@dataclass(frozen=True)
class InputIR:
    name: str

@dataclass(frozen=True)
class RelationshipIR:
    left: str; relation: str; right: str

@dataclass(frozen=True)
class RuleIR:
    name: str
    expression: CompiledExpression
    depends_on: tuple[str, ...] = ()

@dataclass(frozen=True)
class ConceptIR:
    name: str
    version: str
    description: str | None
    inputs: tuple[InputIR, ...]
    relationships: tuple[RelationshipIR, ...]
    rules: tuple[RuleIR, ...]
    unknown_conditions: tuple[CompiledExpression, ...]
    explanation_text: str | None = None

@dataclass(frozen=True)
class CompiledProgram:
    language: str
    version: str
    concepts: tuple[ConceptIR, ...]
    def concept(self, name: str) -> ConceptIR | None:
        for c in self.concepts:
            if c.name == name:
                return c
        return None
    def to_dict(self) -> dict:
        return {"language": self.language, "version": self.version,
                "concepts": [{
                    "name": c.name, "version": c.version,
                    "description": c.description,
                    "inputs": [i.name for i in c.inputs],
                    "relationships": [[r.left, r.relation, r.right]
                                      for r in c.relationships],
                    "rules": [{"name": r.name, "depends_on": list(r.depends_on),
                               "expression": r.expression.to_dict()}
                              for r in c.rules],
                    "unknown_conditions": [e.to_dict() for e in c.unknown_conditions],
                    "explanation_text": c.explanation_text,
                } for c in self.concepts]}
    def canonical_json(self) -> str:
        return json.dumps(self.to_dict(), sort_keys=True, ensure_ascii=False)
    def digest(self) -> str:
        return hashlib.sha256(self.canonical_json().encode("utf-8")).hexdigest()
