"""Typed evidence model. Unknown != False; Unavailable != zero."""
from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from .errors import MizanInputError

class EvidenceStatus(Enum):
    AVAILABLE = "AVAILABLE"; UNKNOWN = "UNKNOWN"
    UNAVAILABLE = "UNAVAILABLE"; CONFLICTED = "CONFLICTED"

class EvidenceKind(Enum):
    FACTUAL = "FACTUAL"; CONTEXTUAL = "CONTEXTUAL"; DERIVED = "DERIVED"

_ALLOWED_TYPES = (bool, int, float, str)

@dataclass(frozen=True)
class EvidenceItem:
    name: str
    value: bool | int | float | str | None = None
    status: EvidenceStatus = EvidenceStatus.AVAILABLE
    kind: EvidenceKind = EvidenceKind.FACTUAL
    source_id: str = ""
    evidence_family: str = ""
    observed_position: int | None = None
    available_at_position: int | None = None
    provenance_id: str = ""
    description: str = ""

    def __post_init__(self):
        if not isinstance(self.name, str) or not self.name:
            raise MizanInputError("evidence name must be a non-empty string")
        if not isinstance(self.status, EvidenceStatus):
            raise MizanInputError(f"invalid evidence status for {self.name!r}")
        if not isinstance(self.kind, EvidenceKind):
            raise MizanInputError(f"invalid evidence kind for {self.name!r}")
        v = self.value
        if self.status in (EvidenceStatus.UNKNOWN, EvidenceStatus.UNAVAILABLE):
            if v is not None:
                raise MizanInputError(
                    f"{self.status.value} evidence {self.name!r} must not carry a value")
        elif self.status is EvidenceStatus.AVAILABLE and v is None:
            raise MizanInputError(f"AVAILABLE evidence {self.name!r} requires a value")
        if v is not None:
            if isinstance(v, bool):
                pass
            elif isinstance(v, int):
                pass
            elif isinstance(v, float):
                if not math.isfinite(v):
                    raise MizanInputError(f"non-finite numeric evidence {self.name!r}")
            elif isinstance(v, str):
                pass
            else:
                raise MizanInputError(
                    f"unsupported evidence value type for {self.name!r}: {type(v).__name__}")

@dataclass(frozen=True)
class EvidenceContext:
    symbol: str
    decision_position: int
    evidence: tuple[EvidenceItem, ...] = ()
    metadata: tuple[tuple[str, str], ...] = ()
    timeline_id: str = ""

    def __post_init__(self):
        if not isinstance(self.decision_position, int) or isinstance(self.decision_position, bool):
            raise MizanInputError("decision_position must be an int")
        seen: set[str] = set()
        for item in self.evidence:
            if item.name in seen:
                raise MizanInputError(f"duplicate evidence item {item.name!r}")
            seen.add(item.name)
            if (item.available_at_position is not None
                    and item.available_at_position > self.decision_position):
                raise MizanInputError(
                    f"future evidence {item.name!r}: available at "
                    f"{item.available_at_position} > decision position "
                    f"{self.decision_position}")

    def get(self, name: str) -> EvidenceItem | None:
        for item in self.evidence:
            if item.name == name:
                return item
        return None

    def metadata_dict(self) -> dict[str, str]:
        return dict(self.metadata)
