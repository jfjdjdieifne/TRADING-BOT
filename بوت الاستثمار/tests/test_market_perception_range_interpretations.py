from datetime import datetime, timezone
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from market_perception.range_interpretations import CoherentRange, observe_range_interaction


def ts(hour):
    return datetime(2023,4,3,hour,tzinfo=timezone.utc)


def range_context():
    return CoherentRange(
        range_id="ETH_1H_RANGE_01",symbol="ETHUSDT",timeframe="1H",
        low_pivot_id="LOW_42",high_pivot_id="HIGH_57",
        low_pivot_known_at=ts(2),high_pivot_known_at=ts(3),
        range_low=90,range_high=110,
        pairing_method="EXPLICIT_SWING_RANGE_PAIR",
        pairing_evidence_ids=("LOW_42","HIGH_57"),
        formed_at=ts(3),known_at=ts(3),
    )


class RangeInterpretationTests(unittest.TestCase):
    def test_lower_boundary_reclaim_is_spring_like_candidate_not_confirmed_spring(self):
        x=observe_range_interaction(range_context(),ts(4),ts(4),95,100,88,96)
        self.assertEqual(x.observation,"LOWER_BOUNDARY_WICK_RECLAIM")
        self.assertEqual(x.wyckoff_like_candidate,"SPRING_LIKE_CANDIDATE")
        self.assertEqual(x.auction_description,"LOWER_BOUNDARY_REJECTION_CANDIDATE")
        self.assertTrue(x.requires_follow_through)
        self.assertAlmostEqual(x.excursion_below,2)

    def test_upper_boundary_rejection_is_upthrust_like_candidate(self):
        x=observe_range_interaction(range_context(),ts(4),ts(4),105,113,100,108)
        self.assertEqual(x.wyckoff_like_candidate,"UPTHRUST_LIKE_CANDIDATE")
        self.assertTrue(x.upper_boundary_rejected)

    def test_close_outside_range_is_not_called_acceptance_without_follow_through(self):
        x=observe_range_interaction(range_context(),ts(4),ts(4),109,114,108,112)
        self.assertEqual(x.observation,"CLOSE_ABOVE_RANGE")
        self.assertIsNone(x.wyckoff_like_candidate)
        self.assertEqual(x.auction_description,"CLOSE_OUTSIDE_RANGE_CANDIDATE")
        self.assertTrue(x.requires_follow_through)

    def test_inside_range_rotation_has_no_spring_or_upthrust_label(self):
        x=observe_range_interaction(range_context(),ts(4),ts(4),100,105,95,103)
        self.assertEqual(x.observation,"RANGE_ROTATION")
        self.assertIsNone(x.wyckoff_like_candidate)
        self.assertFalse(x.requires_follow_through)

    def test_range_requires_explicit_anchor_pairing_evidence(self):
        with self.assertRaises(ValueError):
            CoherentRange(
                range_id="R2",symbol="ETHUSDT",timeframe="1H",
                low_pivot_id="L2",high_pivot_id="H2",
                low_pivot_known_at=ts(1),high_pivot_known_at=ts(2),
                range_low=90,range_high=110,pairing_method="",
                pairing_evidence_ids=(),formed_at=ts(2),known_at=ts(2),
            )

    def test_range_cannot_form_before_both_anchors_are_known(self):
        with self.assertRaises(ValueError):
            CoherentRange(
                range_id="R3",symbol="ETHUSDT",timeframe="1H",
                low_pivot_id="L3",high_pivot_id="H3",
                low_pivot_known_at=ts(1),high_pivot_known_at=ts(3),
                range_low=90,range_high=110,
                pairing_method="EXPLICIT_SWING_RANGE_PAIR",
                pairing_evidence_ids=("L3","H3"),
                formed_at=ts(2),known_at=ts(3),
            )

    def test_range_must_be_known_before_interaction(self):
        with self.assertRaises(ValueError):
            observe_range_interaction(range_context(),ts(2),ts(3),95,100,88,96)


if __name__=="__main__":
    unittest.main()
