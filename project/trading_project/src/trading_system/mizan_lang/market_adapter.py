"""Narrow adapter boundary between repository factual outputs and MIZAN.

Inspected public contracts (2026-12-04):
- trading_system.decision exports CausalEvidenceVectorEngine /
  EvidenceVectorConfig / FeatureSpec (CLOSED 6.1A) -- heavyweight engines,
  not per-item factual records; not consumed automatically here.
- trading_system.ict_engine.displacement exposes DisplacementObservation /
  displacement_trace -- an *interpretation* produced by one operational
  detector, not unquestionable factual truth. MIZAN therefore does NOT
  auto-convert detector output into evidence; a caller must explicitly
  assert each factual item (name/status/value/provenance) itself.

This adapter only builds EvidenceContext from explicitly supplied items.
It imports no private internals, no research modules, no exchange clients,
and requires no network. It infers no resting orders and no intrabar
chronology from OHLC.
"""
from __future__ import annotations
from collections.abc import Iterable, Mapping
from .evidence import (EvidenceContext, EvidenceItem, EvidenceKind,
                       EvidenceStatus)
from .errors import MizanInputError

def _coerce(item) -> EvidenceItem:
    if isinstance(item, EvidenceItem):
        return item
    if isinstance(item, Mapping):
        data = dict(item)
        if "status" in data and isinstance(data["status"], str):
            data["status"] = EvidenceStatus(data["status"])
        if "kind" in data and isinstance(data["kind"], str):
            data["kind"] = EvidenceKind(data["kind"])
        return EvidenceItem(**data)
    raise MizanInputError(
        "adapter items must be EvidenceItem or mapping, "
        f"got {type(item).__name__}")

def build_evidence_context(symbol: str, decision_position: int,
                           evidence_items: Iterable = (),
                           metadata: Mapping[str, str] | None = None,
                           timeline_id: str = "") -> EvidenceContext:
    items = tuple(_coerce(i) for i in evidence_items)
    meta = tuple(sorted((str(k), str(v)) for k, v in (metadata or {}).items()))
    return EvidenceContext(symbol=symbol, decision_position=decision_position,
                           evidence=items, metadata=meta,
                           timeline_id=timeline_id)
