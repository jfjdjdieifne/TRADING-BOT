from datetime import datetime, timezone
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from market_perception.evidence_graph import SupportState
from market_perception.observations import (
    ConfirmedPivot, PivotSide, SwingSequence, VolumeEffort, compare_smt_lows,
)
from market_perception.range_interpretations import CoherentRange, observe_range_interaction
from market_perception.school_views import (
    auction_view, price_action_view, smt_view, to_claim,
    volume_spread_view, wyckoff_range_view,
)


def ts(hour):
    return datetime(2023,4,3,hour,tzinfo=timezone.utc)


class SchoolViewTests(unittest.TestCase):
    def test_price_action_view_reports_confirmed_higher_high_higher_low(self):
        seq=SwingSequence("HIGHER","HIGHER","UP_SEQUENCE",100,110,90,95,("h1","h2","l1","l2"))
        view=price_action_view(seq)
        self.assertEqual(view.school,"PRICE_ACTION")
        self.assertEqual(view.state,SupportState.SUPPORTED)
        self.assertIn("both advanced",view.statement)

    def test_wyckoff_spring_like_candidate_requires_follow_through(self):
        r=CoherentRange(
            range_id="R1",symbol="ETHUSDT",timeframe="1H",
            low_pivot_id="L1",high_pivot_id="H1",
            low_pivot_known_at=ts(1),high_pivot_known_at=ts(2),
            range_low=90,range_high=110,
            pairing_method="EXPLICIT_SWING_RANGE_PAIR",
            pairing_evidence_ids=("L1","H1"),
            formed_at=ts(2),known_at=ts(2),
        )
        x=observe_range_interaction(r,ts(3),ts(3),95,100,88,96)
        view=wyckoff_range_view(x,("sweep1","reclaim1"))
        self.assertEqual(view.school,"WYCKOFF")
        self.assertEqual(view.state,SupportState.SUPPORTED)
        self.assertTrue(view.conditions_required)

    def test_auction_close_outside_is_not_accepted_without_follow_through(self):
        r=CoherentRange(
            range_id="R1",symbol="ETHUSDT",timeframe="1H",
            low_pivot_id="L1",high_pivot_id="H1",
            low_pivot_known_at=ts(1),high_pivot_known_at=ts(2),
            range_low=90,range_high=110,
            pairing_method="EXPLICIT_SWING_RANGE_PAIR",
            pairing_evidence_ids=("L1","H1"),
            formed_at=ts(2),known_at=ts(2),
        )
        x=observe_range_interaction(r,ts(3),ts(3),109,114,108,112)
        view=auction_view(x,("bar1",))
        self.assertEqual(view.state,SupportState.SUPPORTED)
        self.assertIn("acceptance",view.conditions_required[0])

    def test_volume_spread_view_keeps_measurements_without_threshold(self):
        effort=VolumeEffort(150,4,130,150/130,0.75,2.0,0.5)
        view=volume_spread_view(effort,("candle1",))
        self.assertEqual(view.school,"VOLUME_SPREAD")
        self.assertIn("relative volume",view.statement)
        self.assertTrue(view.conditions_required)

    def test_smt_view_preserves_aligned_pivot_requirement(self):
        comparison=compare_smt_lows(90,85,50,52)
        view=smt_view(comparison,("primary-low","peer-low"))
        self.assertEqual(view.school,"SMT")
        self.assertEqual(view.state,SupportState.SUPPORTED)
        self.assertIn("time-aligned",view.conditions_required[0])

    def test_school_view_converts_to_a_traceable_claim(self):
        seq=SwingSequence("HIGHER","HIGHER","UP_SEQUENCE",100,110,90,95,("h1","h2","l1","l2"))
        claim=to_claim(price_action_view(seq),"pa-claim",ts(5))
        self.assertEqual(claim.evidence_ids,seq.evidence_ids)
        self.assertEqual(claim.known_at,ts(5))

    def test_supported_smt_without_evidence_is_not_supported_claim(self):
        comparison=compare_smt_lows(90,85,50,52)
        view=smt_view(comparison,())
        self.assertEqual(view.state,SupportState.UNSUPPORTED)


if __name__=="__main__":
    unittest.main()
