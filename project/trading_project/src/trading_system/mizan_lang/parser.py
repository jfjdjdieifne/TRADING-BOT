"""MIZAN grammar (Lark) and AST construction. Parsing never executes concepts."""
from __future__ import annotations
from pathlib import Path
from lark import Lark, Token, Tree
from lark.exceptions import LarkError
from .ast_nodes import (ConceptNode, DescriptionNode, ExprKind, ExpressionNode,
                        InputNode, ProgramNode, RelationshipNode, RuleNode,
                        UnknownConditionNode)
from .errors import MizanParseError, SourceLocation

_GRAMMAR = r'''
start: language_decl concept+
language_decl: "LANGUAGE" IDENT "VERSION" STRING
concept: "CONCEPT" IDENT "VERSION" STRING "{" concept_item* "}"
concept_item: description | input_decl | relation_decl | rule_decl
            | unknown_decl | explain_decl
description: "DESCRIPTION" TRIPLE_STRING
input_decl: "INPUT" IDENT
relation_decl: "RELATION" IDENT RELATION_OP IDENT
rule_decl: "RULE" IDENT ":" "WHEN" expr
unknown_decl: "UNKNOWN_IF" expr "IS" "UNKNOWN"
explain_decl: "EXPLAIN" TRIPLE_STRING
expr: or_expr
or_expr: and_expr ("OR" and_expr)*
and_expr: not_expr ("AND" not_expr)*
not_expr: "NOT" not_expr -> neg
        | atom
atom: "(" expr ")" | IDENT
RELATION_OP: "RELEVANT_TO"
TRIPLE_STRING: /"""(.|\n)*?"""/s
STRING: /"[^"\n]*"/
IDENT: /[A-Za-z_][A-Za-z0-9_]*/
%import common.WS
%ignore WS
%ignore /#[^\n]*/
'''

_PARSER = Lark(_GRAMMAR, parser="lalr", propagate_positions=True)

def _loc(meta, source_name: str) -> SourceLocation:
    return SourceLocation(source_name, getattr(meta, "line", None),
                          getattr(meta, "column", None))

def _unquote(tok: Token) -> str:
    s = str(tok)
    if s.startswith('"""'):
        return s[3:-3].strip("\n")
    return s[1:-1]

def _expr(node, source_name: str) -> ExpressionNode:
    if isinstance(node, Token):
        return ExpressionNode(ExprKind.IDENT, name=str(node))
    if node.data == "atom":
        return _expr(node.children[0], source_name)
    if node.data == "neg":
        return ExpressionNode(ExprKind.NOT,
                              children=(_expr(node.children[0], source_name),),
                              location=_loc(node.meta, source_name))
    if node.data in ("and_expr", "or_expr"):
        kind = ExprKind.AND if node.data == "and_expr" else ExprKind.OR
        children = tuple(_expr(c, source_name) for c in node.children)
        cur = children[0]
        for nxt in children[1:]:
            cur = ExpressionNode(kind, children=(cur, nxt),
                                 location=_loc(node.meta, source_name))
        return cur
    if node.data in ("expr", "not_expr"):
        return _expr(node.children[0], source_name)
    raise MizanParseError(f"unsupported expression node {node.data!r}")

def parse_source(source: str, source_name: str = "<memory>") -> ProgramNode:
    try:
        tree = _PARSER.parse(source)
    except LarkError as exc:
        line = getattr(exc, "line", None); col = getattr(exc, "column", None)
        raise MizanParseError(str(exc).splitlines()[0] if str(exc) else "parse error",
                              SourceLocation(source_name, line, col)) from exc
    lang_tok = None; version = ""; concepts: list[ConceptNode] = []
    for child in tree.children:
        if child.data == "language_decl":
            lang_tok, version_tok = child.children
            version = _unquote(version_tok)
        elif child.data == "concept":
            name_tok, ver_tok = child.children[0], child.children[1]
            desc = None; inputs = []; rels = []; rules = []; unknowns = []
            explain = None
            for _item in child.children[2:]:
                item = (_item.children[0]
                        if _item.data == "concept_item" else _item)
                if item.data == "description":
                    desc = DescriptionNode(_unquote(item.children[0]),
                                           _loc(item.meta, source_name))
                elif item.data == "input_decl":
                    inputs.append(InputNode(str(item.children[0]),
                                            _loc(item.meta, source_name)))
                elif item.data == "relation_decl":
                    left, op, right = item.children
                    rels.append(RelationshipNode(str(left), str(op), str(right),
                                                 _loc(item.meta, source_name)))
                elif item.data == "rule_decl":
                    rules.append(RuleNode(str(item.children[0]),
                                          _expr(item.children[1], source_name),
                                          _loc(item.meta, source_name)))
                elif item.data == "unknown_decl":
                    unknowns.append(UnknownConditionNode(
                        _expr(item.children[0], source_name),
                        _loc(item.meta, source_name)))
                elif item.data == "explain_decl":
                    explain = _unquote(item.children[0])
            concepts.append(ConceptNode(
                name=str(name_tok), version=_unquote(ver_tok), description=desc,
                inputs=tuple(inputs), relationships=tuple(rels), rules=tuple(rules),
                unknown_conditions=tuple(unknowns), explanation_text=explain,
                location=_loc(child.meta, source_name)))
    return ProgramNode(language=str(lang_tok) if lang_tok else "",
                       version=version, concepts=tuple(concepts),
                       location=SourceLocation(source_name, 1, 1))

def parse_file(path: str | Path) -> ProgramNode:
    p = Path(path)
    return parse_source(p.read_text(encoding="utf-8"), source_name=str(p))
