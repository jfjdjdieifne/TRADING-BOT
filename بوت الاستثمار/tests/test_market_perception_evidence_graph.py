from datetime import datetime, timezone
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from market_perception.evidence_graph import (
    CausalRelation,
    DecisionState,
    EvidenceClaim,
    EvidenceEvent,
    EvidenceGraph,
    RelationKind,
    SupportState,
    decision_from_claims,
)


def ts(hour, minute=0):
    return datetime(2023, 4, 3, hour, minute, tzinfo=timezone.utc)


def event(event_id, kind, occurred, known, **kwargs):
    return EvidenceEvent(
        event_id=event_id, symbol="ETHUSDT", timeframe="5m", kind=kind,
        occurred_at=occurred, known_at=known, source_ref="raw_ohlcv:test",
        **kwargs,
    )


class EvidenceGraphTests(unittest.TestCase):
    def test_snapshot_excludes_events_not_yet_known(self):
        g=EvidenceGraph("ETHUSDT")
        g.add_event(event("sweep","POOL_INTERACTION",ts(10),ts(10,5),
                          pool_id="SSL_1H_42",interaction_id="SSL_1H_42:01"))
        g.add_event(event("future","STRUCTURE_BREAK_CANDIDATE",ts(10,10),ts(10,15)))
        snap=g.snapshot(ts(10,10))
        self.assertEqual([x.event_id for x in snap.events],["sweep"])

    def test_cause_must_be_known_before_effect(self):
        g=EvidenceGraph("ETHUSDT")
        g.add_event(event("mss","MSS_CANDIDATE",ts(10,10),ts(10,15)))
        g.add_event(event("sweep","SWEEP_CANDIDATE",ts(10),ts(10,5)))
        g.add_relation(CausalRelation("r1","sweep","mss",RelationKind.CAUSED))
        with self.assertRaises(ValueError):
            g.add_relation(CausalRelation("r2","mss","sweep",RelationKind.CAUSED))

    def test_precedes_records_sequence_without_claiming_causality(self):
        g=EvidenceGraph("ETHUSDT")
        g.add_event(event("reclaim","POOL_RECLAIM",ts(10),ts(10,5)))
        g.add_event(event("break","STRUCTURE_BREAK_CANDIDATE",ts(10,10),ts(10,15)))
        g.add_relation(CausalRelation("sequence","reclaim","break",RelationKind.PRECEDES))
        self.assertEqual(len(g.snapshot(ts(11)).relations),1)

    def test_cause_must_be_known_before_effect_occurs(self):
        g=EvidenceGraph("ETHUSDT")
        g.add_event(event("source","SWEEP_CANDIDATE",ts(10),ts(10,15)))
        g.add_event(event("effect","MSS_CANDIDATE",ts(10,10),ts(10,20)))
        with self.assertRaises(ValueError):
            g.add_relation(CausalRelation("late_cause","source","effect",RelationKind.CAUSED))

    def test_same_close_timestamp_is_not_enough_to_claim_causality(self):
        g=EvidenceGraph("ETHUSDT")
        g.add_event(event("source","SWEEP_CANDIDATE",ts(10),ts(10,10)))
        g.add_event(event("effect","MSS_CANDIDATE",ts(10,10),ts(10,15)))
        with self.assertRaises(ValueError):
            g.add_relation(CausalRelation("same_close","source","effect",RelationKind.CAUSED))

    def test_repeated_interactions_share_pool_but_keep_unique_identity(self):
        g=EvidenceGraph("ETHUSDT")
        g.add_event(event("tap1","POOL_INTERACTION",ts(10),ts(10,5),
                          pool_id="SSL_1H_42",interaction_id="SSL_1H_42:01"))
        g.add_event(event("tap2","POOL_INTERACTION",ts(10,20),ts(10,25),
                          pool_id="SSL_1H_42",interaction_id="SSL_1H_42:02"))
        g.add_relation(CausalRelation("same","tap1","tap2",RelationKind.SAME_POOL))
        g.validate_pool_interactions()
        self.assertEqual(len(g.snapshot(ts(11)).events),2)

    def test_breach_and_reclaim_can_share_one_interaction_id(self):
        g=EvidenceGraph("ETHUSDT")
        g.add_event(event("breach","POOL_BREACH",ts(10),ts(10,5),
                          pool_id="SSL_A",interaction_id="SSL_A:episode1"))
        g.add_event(event("reclaim","POOL_RECLAIM",ts(10,5),ts(10,5),
                          pool_id="SSL_A",interaction_id="SSL_A:episode1"))
        g.validate_pool_interactions()

    def test_one_interaction_id_cannot_belong_to_two_pools(self):
        g=EvidenceGraph("ETHUSDT")
        g.add_event(event("breach_a","POOL_BREACH",ts(10),ts(10,5),
                          pool_id="SSL_A",interaction_id="episode1"))
        g.add_event(event("breach_b","POOL_BREACH",ts(10,10),ts(10,15),
                          pool_id="SSL_B",interaction_id="episode1"))
        with self.assertRaises(ValueError):
            g.validate_pool_interactions()

    def test_claim_cannot_use_future_evidence(self):
        g=EvidenceGraph("ETHUSDT")
        g.add_event(event("fvg","FVG_FORMED",ts(10),ts(10,5)))
        g.add_event(event("later","DISPLACEMENT_CANDIDATE",ts(10,30),ts(10,35)))
        claim=EvidenceClaim("claim1","ICT","FVG caused displacement",
                            SupportState.SUPPORTED,("later",),(),ts(10,20))
        with self.assertRaises(ValueError):
            g.add_claim(claim)

    def test_no_trade_is_valid_default_when_evidence_conflicts(self):
        supported=EvidenceClaim("c1","PRICE_ACTION","Higher highs and higher lows",
                                SupportState.SUPPORTED,("e1",),(),ts(10,20))
        contested=EvidenceClaim("c2","WYCKOFF","Possible distribution",
                                SupportState.CONTESTED,("e2",),("e1",),ts(10,20))
        self.assertEqual(decision_from_claims([supported,contested]),DecisionState.NO_TRADE)
        self.assertEqual(decision_from_claims([]),DecisionState.NO_TRADE)

    def test_timestamps_must_be_aware_utc(self):
        with self.assertRaises(ValueError):
            EvidenceEvent("bad","ETHUSDT","5m","SWEEP",datetime(2023,1,1),
                          datetime(2023,1,1,tzinfo=timezone.utc),"raw")


if __name__=="__main__":
    unittest.main()
