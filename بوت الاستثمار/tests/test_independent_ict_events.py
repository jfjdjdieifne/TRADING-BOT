import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
import reconstruct_independent_ict_events as audit


class IndependentICTEventTests(unittest.TestCase):
    def test_pivot_is_only_known_after_right_confirmation_bars(self):
        idx = pd.date_range("2023-01-01", periods=5, freq="1h", tz="UTC")
        d = pd.DataFrame({
            "Open":[8,7,6,7,8],
            "High":[10,9,8,9,10],
            "Low":[7,6,5,6,7],
            "Close":[8,7,6,7,8],
            "Volume":[1]*5,
        }, index=idx)
        found = audit.pivots(d, 2)
        low = next(x for x in found if x["kind"]=="LOW")
        self.assertEqual(low["pivot_i"], 2)
        self.assertEqual(low["known_i"], 4)

    def test_incomplete_higher_timeframe_bin_is_excluded(self):
        idx = pd.date_range("2023-01-01", periods=12, freq="5min", tz="UTC")
        d = pd.DataFrame({
            "Open":np.ones(12), "High":np.ones(12)*2,
            "Low":np.ones(12)*0.5, "Close":np.ones(12),
            "Volume":np.ones(12),
        }, index=idx)
        d.attrs["missing_5m_timestamps"] = 0
        complete = audit.make_tf(d, "1h", 12)
        self.assertEqual(len(complete), 1)
        d_missing = d.drop(index=idx[5]).copy()
        d_missing.attrs["missing_5m_timestamps"] = 1
        incomplete = audit.make_tf(d_missing, "1h", 12)
        self.assertEqual(len(incomplete), 0)

    def test_sweep_and_later_reclaim_are_separate_events(self):
        idx = pd.date_range("2023-01-01", periods=8, freq="1h", tz="UTC")
        d = pd.DataFrame({
            "Open":[8,7,6,7,8,4.5,5.5,6],
            "High":[10,9,8,9,10,9,10,9],
            "Low":[7,6,5,6,7,4,5.5,5.8],
            "Close":[8,7,6,7,8,4.5,6,6.5],
            "Volume":[1]*8,
        }, index=idx)
        d.attrs["missing_5m_timestamps"] = 0
        events, _, _ = audit.event_replay(
            "TEST","TESTUSDT","1H",d,idx[7]
        )
        hit = [x for x in events
               if x["event"]=="CANDIDATE_SSL_SWEEP"
               and x["pivot_time"]==str(idx[2])]
        self.assertEqual(len(hit), 1)
        self.assertEqual(hit[0]["event_time"],str(idx[5]))
        self.assertTrue(hit[0]["reclaim_confirmed"])
        self.assertEqual(hit[0]["reclaim_time"],str(idx[6]))
        self.assertEqual(hit[0]["bars_sweep_to_reclaim"],1)

    def test_event_replay_never_emits_entry_or_future_bar(self):
        idx = pd.date_range("2023-01-01", periods=40, freq="1h", tz="UTC")
        close = np.linspace(10,12,len(idx))
        d = pd.DataFrame({
            "Open":close, "High":close+0.5, "Low":close-0.5,
            "Close":close, "Volume":np.ones(len(idx)),
        }, index=idx)
        d.attrs["missing_5m_timestamps"] = 0
        cutoff = idx[30]
        events, gaps, summary = audit.event_replay(
            "TEST","TESTUSDT","1H",d,cutoff
        )
        self.assertEqual(summary["last_available_bar_end"],str(idx[29]))
        self.assertTrue(all(pd.Timestamp(x["event_time"]) < cutoff for x in events))
        self.assertTrue(all(pd.Timestamp(x["formation_time"]) < cutoff for x in gaps))


if __name__ == "__main__":
    unittest.main()
