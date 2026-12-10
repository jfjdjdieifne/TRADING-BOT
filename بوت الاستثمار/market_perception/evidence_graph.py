"""Evidence-first causal graph primitives.

This module intentionally contains no trading thresholds, indicator weights,
probability scores, or BUY/SELL rules. It preserves observable events,
when they occurred, when they became knowable, their lineage, and competing
interpretations. Downstream perception modules can add evidence without
silently converting a candidate label into market truth.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Iterable, Mapping


class RelationKind(str, Enum):
    CAUSED = "CAUSED"
    PRECEDES = "PRECEDES"
    SUPPORTS = "SUPPORTS"
    CONTRADICTS = "CONTRADICTS"
    INVALIDATES = "INVALIDATES"
    SAME_POOL = "SAME_POOL"
    CONTEXT_FOR = "CONTEXT_FOR"


class SupportState(str, Enum):
    SUPPORTED = "SUPPORTED"
    CONTESTED = "CONTESTED"
    UNSUPPORTED = "UNSUPPORTED"
    REJECTED = "REJECTED"


class DecisionState(str, Enum):
    LONG_SETUP = "LONG_SETUP"
    SHORT_SETUP = "SHORT_SETUP"
    WAIT_FOR_CONFIRMATION = "WAIT_FOR_CONFIRMATION"
    NO_TRADE = "NO_TRADE"


def _require_aware_utc(value: datetime, field_name: str) -> None:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field_name} must be timezone-aware")
    if value.utcoffset().total_seconds() != 0:
        raise ValueError(f"{field_name} must be normalized to UTC")


@dataclass(frozen=True)
class EvidenceEvent:
    """One immutable observation, distinct from the interpretation built on it."""

    event_id: str
    symbol: str
    timeframe: str
    kind: str
    occurred_at: datetime
    known_at: datetime
    source_ref: str
    source_bar_index: int | None = None
    side: str | None = None
    pool_id: str | None = None
    interaction_id: str | None = None
    price_low: float | None = None
    price_high: float | None = None
    reference_price: float | None = None
    attributes: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        for name in ("occurred_at", "known_at"):
            _require_aware_utc(getattr(self, name), name)
        if self.known_at < self.occurred_at:
            raise ValueError("known_at cannot precede occurred_at")
        if not self.event_id or not self.symbol or not self.timeframe or not self.kind:
            raise ValueError("event identity fields must be non-empty")
        if self.price_low is not None and self.price_high is not None:
            if self.price_low > self.price_high:
                raise ValueError("price_low cannot exceed price_high")
        if self.interaction_id is not None and self.pool_id is None:
            raise ValueError("interaction_id requires a stable pool_id")


@dataclass(frozen=True)
class CausalRelation:
    relation_id: str
    source_event_id: str
    target_event_id: str
    kind: RelationKind
    rationale: str = ""


@dataclass(frozen=True)
class EvidenceClaim:
    """A school-specific interpretation with explicit support and contradiction."""

    claim_id: str
    school: str
    statement: str
    state: SupportState
    evidence_ids: tuple[str, ...]
    counter_evidence_ids: tuple[str, ...]
    known_at: datetime

    def __post_init__(self) -> None:
        _require_aware_utc(self.known_at, "known_at")
        if not self.claim_id or not self.school or not self.statement:
            raise ValueError("claim identity and statement must be non-empty")
        if not self.evidence_ids and self.state == SupportState.SUPPORTED:
            raise ValueError("a supported claim must cite at least one evidence event")


@dataclass(frozen=True)
class MarketScenario:
    scenario_id: str
    side: str
    horizon: str
    conditions: tuple[str, ...]
    invalidations: tuple[str, ...]
    target_pool_ids: tuple[str, ...] = ()
    state: str = "HYPOTHESIS"


@dataclass(frozen=True)
class EvidenceSnapshot:
    symbol: str
    decision_time: datetime
    events: tuple[EvidenceEvent, ...]
    relations: tuple[CausalRelation, ...]
    claims: tuple[EvidenceClaim, ...]

    def __post_init__(self) -> None:
        _require_aware_utc(self.decision_time, "decision_time")
        future = [e.event_id for e in self.events if e.known_at > self.decision_time]
        if future:
            raise ValueError(f"snapshot contains events not yet knowable: {future[:5]}")


class EvidenceGraph:
    """In-memory graph with strict known-at and causal-order validation."""

    def __init__(self, symbol: str) -> None:
        if not symbol:
            raise ValueError("symbol must be non-empty")
        self.symbol = symbol
        self._events: dict[str, EvidenceEvent] = {}
        self._relations: dict[str, CausalRelation] = {}
        self._claims: dict[str, EvidenceClaim] = {}

    @property
    def events(self) -> tuple[EvidenceEvent, ...]:
        return tuple(self._events.values())

    @property
    def relations(self) -> tuple[CausalRelation, ...]:
        return tuple(self._relations.values())

    @property
    def claims(self) -> tuple[EvidenceClaim, ...]:
        return tuple(self._claims.values())

    def add_event(self, event: EvidenceEvent) -> None:
        if event.symbol != self.symbol:
            raise ValueError("event symbol does not match graph symbol")
        if event.event_id in self._events:
            raise ValueError(f"duplicate event_id: {event.event_id}")
        self._events[event.event_id] = event

    def add_relation(self, relation: CausalRelation) -> None:
        if relation.relation_id in self._relations:
            raise ValueError(f"duplicate relation_id: {relation.relation_id}")
        if relation.source_event_id not in self._events or relation.target_event_id not in self._events:
            raise KeyError("relation endpoints must already exist")
        source = self._events[relation.source_event_id]
        target = self._events[relation.target_event_id]
        if relation.kind == RelationKind.CAUSED:
            if source.occurred_at > target.occurred_at or source.known_at >= target.occurred_at:
                raise ValueError("a cause must be knowable strictly before the effect occurs")
        if relation.kind == RelationKind.PRECEDES:
            if source.occurred_at >= target.occurred_at or source.known_at > target.known_at:
                raise ValueError("PRECEDES requires a strictly earlier event known by the target")
        if relation.kind == RelationKind.SAME_POOL:
            if not source.pool_id or source.pool_id != target.pool_id:
                raise ValueError("SAME_POOL relation requires the same non-empty pool_id")
        self._relations[relation.relation_id] = relation

    def add_claim(self, claim: EvidenceClaim) -> None:
        if claim.claim_id in self._claims:
            raise ValueError(f"duplicate claim_id: {claim.claim_id}")
        refs = set(claim.evidence_ids) | set(claim.counter_evidence_ids)
        missing = refs - self._events.keys()
        if missing:
            raise KeyError(f"claim references unknown events: {sorted(missing)}")
        future = [eid for eid in refs if self._events[eid].known_at > claim.known_at]
        if future:
            raise ValueError(f"claim uses evidence not yet knowable: {future[:5]}")
        self._claims[claim.claim_id] = claim

    def snapshot(self, decision_time: datetime) -> EvidenceSnapshot:
        _require_aware_utc(decision_time, "decision_time")
        events = tuple(sorted(
            (e for e in self._events.values() if e.known_at <= decision_time),
            key=lambda e: (e.known_at, e.event_id),
        ))
        event_ids = {e.event_id for e in events}
        relations = tuple(
            r for r in self._relations.values()
            if r.source_event_id in event_ids and r.target_event_id in event_ids
        )
        claims = tuple(
            c for c in self._claims.values()
            if c.known_at <= decision_time
            and set(c.evidence_ids + c.counter_evidence_ids).issubset(event_ids)
        )
        return EvidenceSnapshot(self.symbol, decision_time, events, relations, claims)

    def validate_pool_interactions(self) -> None:
        """Require each interaction ID to map to exactly one stable pool."""
        seen: dict[str, str] = {}
        for event in self._events.values():
            if event.interaction_id is None:
                continue
            pool_id = event.pool_id or ""
            prior_pool = seen.get(event.interaction_id)
            if prior_pool is not None and prior_pool != pool_id:
                raise ValueError(
                    f"interaction_id {event.interaction_id} is assigned to multiple pools"
                )
            seen[event.interaction_id] = pool_id

    def validate_no_future_relations(self) -> None:
        for relation in self._relations.values():
            source = self._events[relation.source_event_id]
            target = self._events[relation.target_event_id]
            if relation.kind == RelationKind.CAUSED and source.known_at >= target.occurred_at:
                raise ValueError(f"cause was not knowable when effect occurred: {relation.relation_id}")
            if relation.kind == RelationKind.PRECEDES and (
                source.occurred_at >= target.occurred_at or source.known_at > target.known_at
            ):
                raise ValueError(f"invalid temporal precedence: {relation.relation_id}")


def decision_from_claims(claims: Iterable[EvidenceClaim]) -> DecisionState:
    """Conservative default: conflicting/insufficient evidence remains NO_TRADE."""
    items = tuple(claims)
    supported = [c for c in items if c.state == SupportState.SUPPORTED]
    contested = [c for c in items if c.state in (SupportState.CONTESTED, SupportState.REJECTED)]
    if not supported or contested:
        return DecisionState.NO_TRADE
    # This primitive deliberately does not infer direction from prose or scores.
    return DecisionState.WAIT_FOR_CONFIRMATION
