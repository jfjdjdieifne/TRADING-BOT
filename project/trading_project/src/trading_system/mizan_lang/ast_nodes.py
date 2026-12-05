"""Immutable typed AST for MIZAN. No executable Python is stored in nodes."""
from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from .errors import SourceLocation

class ExprKind(Enum):
    IDENT = "IDENT"; AND = "AND"; OR = "OR"; NOT = "NOT"

@dataclass(frozen=True)
class ExpressionNode:
    kind: ExprKind
    name: str | None = None
    children: tuple["ExpressionNode", ...] = ()
    location: SourceLocation | None = None
    def identifiers(self) -> tuple[str, ...]:
        if self.kind is ExprKind.IDENT:
            return (self.name,) if self.name else ()
        out: list[str] = []
        for c in self.children:
            out.extend(c.identifiers())
        return tuple(out)

@dataclass(frozen=True)
class DescriptionNode:
    text: str
    location: SourceLocation | None = None

@dataclass(frozen=True)
class InputNode:
    name: str
    location: SourceLocation | None = None

@dataclass(frozen=True)
class RelationshipNode:
    left: str
    relation: str
    right: str
    location: SourceLocation | None = None

@dataclass(frozen=True)
class RuleNode:
    name: str
    expression: ExpressionNode
    location: SourceLocation | None = None

@dataclass(frozen=True)
class UnknownConditionNode:
    expression: ExpressionNode
    location: SourceLocation | None = None

@dataclass(frozen=True)
class ConceptNode:
    name: str
    version: str
    description: DescriptionNode | None = None
    inputs: tuple[InputNode, ...] = ()
    relationships: tuple[RelationshipNode, ...] = ()
    rules: tuple[RuleNode, ...] = ()
    unknown_conditions: tuple[UnknownConditionNode, ...] = ()
    explanation_text: str | None = None
    location: SourceLocation | None = None

@dataclass(frozen=True)
class ProgramNode:
    language: str
    version: str
    concepts: tuple[ConceptNode, ...] = ()
    location: SourceLocation | None = None
