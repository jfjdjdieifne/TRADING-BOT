"""Typed MIZAN exceptions. Compiler errors are never converted to UNKNOWN."""
from __future__ import annotations
from dataclasses import dataclass

@dataclass(frozen=True)
class SourceLocation:
    source_name: str = "<memory>"
    line: int | None = None
    column: int | None = None
    def __str__(self) -> str:
        loc = self.source_name
        if self.line is not None:
            loc += f":{self.line}"
            if self.column is not None:
                loc += f":{self.column}"
        return loc

class MizanError(Exception):
    def __init__(self, message: str, location: SourceLocation | None = None):
        self.location = location
        super().__init__(f"{location}: {message}" if location else message)

class MizanLexError(MizanError): pass
class MizanParseError(MizanError): pass
class MizanSemanticError(MizanError): pass
class MizanCompileError(MizanError): pass
class MizanRuntimeError(MizanError): pass
class MizanInputError(MizanError): pass
