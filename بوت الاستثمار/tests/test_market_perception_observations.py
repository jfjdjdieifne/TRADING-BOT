from datetime import datetime, timezone
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from market_perception.observations import (
    ConfirmedPivot, PivotSide, compare_smt_highs, compare_smt_lows,
    measure_candle, measure_volume_effort, read_swing_sequence,
)


def ts(hour):
    return datetime(2023,4,3,hour,tzinfo=timezone.utc)


class ObservationTests(unittest.TestCase):
    def test_candle_geometry_and_inside_bar_are_exact(self):
        m=measure_candle(
            open_=10,high=12,low=9,close=11,volume=150,atr=2,
            prior_open=10.5,prior_high=12.5,prior_low=8.5,prior_close=10.8,
            prior_volume_baseline=100,
        )
        self.assertEqual(m.body,1)
        self.assertEqual(m.range,3)
        self.assertEqual(m.upper_wick,1)
        self.assertEqual(m.lower_wick,1)
        self.assertAlmostEqual(m.body_fraction,1/3)
        self.assertAlmostEqual(m.close_location,2/3)
        self.assertEqual(m.volume_multiple,1.5)
        self.assertTrue(m.inside_bar)
        self.assertFalse(m.outside_bar)
        self.assertFalse(m.bullish_engulfing)

    def test_engulfing_pattern_is_a_geometry_observation(self):
        bull=measure_candle(
            open_=9,high=12,low=8,close=11,volume=1,
            prior_open=10,prior_high=10.5,prior_low=8.5,prior_close=9,
        )
        bear=measure_candle(
            open_=11,high=12,low=8,close=9,volume=1,
            prior_open=10,prior_high=11.5,prior_low=9.5,prior_close=11,
        )
        self.assertTrue(bull.bullish_engulfing)
        self.assertTrue(bear.bearish_engulfing)

    def test_swing_sequence_uses_only_pivots_known_by_cutoff(self):
        pivots=[
            ConfirmedPivot("h1",PivotSide.HIGH,100,ts(1),ts(2)),
            ConfirmedPivot("h2",PivotSide.HIGH,110,ts(3),ts(4)),
            ConfirmedPivot("l1",PivotSide.LOW,90,ts(1),ts(2)),
            ConfirmedPivot("l2",PivotSide.LOW,95,ts(3),ts(4)),
            ConfirmedPivot("future",PivotSide.HIGH,120,ts(5),ts(6)),
        ]
        result=read_swing_sequence(pivots,ts(5))
        self.assertEqual(result.high_sequence,"HIGHER")
        self.assertEqual(result.low_sequence,"HIGHER")
        self.assertEqual(result.combined_sequence,"UP_SEQUENCE")
        self.assertNotIn("future",result.evidence_ids)

    def test_partial_structure_is_not_forced_into_trend(self):
        pivots=[
            ConfirmedPivot("h1",PivotSide.HIGH,100,ts(1),ts(2)),
            ConfirmedPivot("h2",PivotSide.HIGH,110,ts(3),ts(4)),
        ]
        result=read_swing_sequence(pivots,ts(5))
        self.assertEqual(result.combined_sequence,"PARTIAL")

    def test_volume_effort_returns_continuous_descriptors_not_labels(self):
        result=measure_volume_effort(
            volume=150,prior_same_slot_volumes=[100,120,140,160],
            candle_range=4,atr=2,body=2,
        )
        self.assertEqual(result.prior_same_slot_count,4)
        self.assertEqual(result.prior_same_slot_median,130)
        self.assertAlmostEqual(result.relative_volume,150/130)
        self.assertAlmostEqual(result.prior_same_slot_percentile,0.75)
        self.assertEqual(result.spread_atr,2)
        self.assertEqual(result.body_fraction,0.5)

    def test_bullish_smt_candidate_requires_primary_lower_low_peer_holds(self):
        x=compare_smt_lows(90,85,50,52)
        self.assertEqual(x["kind"],"BULLISH_SMT_CANDIDATE")
        self.assertTrue(x["requires_aligned_confirmed_pivots"])
        y=compare_smt_lows(90,85,50,45)
        self.assertEqual(y["kind"],"NO_BULLISH_SMT")

    def test_bearish_smt_candidate_requires_primary_higher_high_peer_fails(self):
        x=compare_smt_highs(110,115,60,58)
        self.assertEqual(x["kind"],"BEARISH_SMT_CANDIDATE")
        y=compare_smt_highs(110,115,60,65)
        self.assertEqual(y["kind"],"NO_BEARISH_SMT")

    def test_naive_pivot_timestamps_are_rejected(self):
        with self.assertRaises(ValueError):
            ConfirmedPivot("bad",PivotSide.HIGH,1,datetime(2023,1,1),ts(2))


if __name__=="__main__":
    unittest.main()
