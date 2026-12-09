from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from engine.causal_primitives import (  # noqa: E402
    resample_causal_tf,
    resample_causal_tf_complete,
)


def frame(index: pd.DatetimeIndex) -> pd.DataFrame:
    values = [100.0 + i for i in range(len(index))]
    return pd.DataFrame({
        "Open": values,
        "High": [v + 1 for v in values],
        "Low": [v - 1 for v in values],
        "Close": [v + 0.5 for v in values],
    }, index=index)


class CompleteResamplingTests(unittest.TestCase):
    def test_drops_only_bins_with_missing_constituents(self) -> None:
        index = pd.date_range(
        "2023-03-24 12:00:00", periods=36, freq="5min", tz="UTC"
        ).delete(2)
        source = frame(index)

        legacy = resample_causal_tf(source, "15min")
        strict = resample_causal_tf_complete(source, "15min", "5min")

    # The legacy API remains unchanged and exposes the incomplete 12:00 bin.
        assert pd.Timestamp("2023-03-24 12:15:00", tz="UTC") in legacy.index
    # The opt-in API excludes it, while preserving later complete bins.
        assert pd.Timestamp("2023-03-24 12:15:00", tz="UTC") not in strict.index
        assert pd.Timestamp("2023-03-24 12:30:00", tz="UTC") in strict.index
        assert len(strict) == len(legacy) - 1


    def test_drops_partial_tail_without_filling(self) -> None:
        index = pd.date_range(
        "2023-01-01 00:00:00", periods=4, freq="5min", tz="UTC"
        )
        source = frame(index)

        strict = resample_causal_tf_complete(source, "15min", "5min")

        assert len(strict) == 1
        assert strict.index[0] == pd.Timestamp("2023-01-01 00:15:00", tz="UTC")


    def test_rejects_duplicate_or_unordered_source_times(self) -> None:
        base = pd.date_range(
        "2023-01-01 00:00:00", periods=4, freq="5min", tz="UTC"
        )
        with self.assertRaisesRegex(ValueError, "unique"):
            resample_causal_tf_complete(frame(base.insert(2, base[1])), "15min", "5min")
        with self.assertRaisesRegex(ValueError, "monotonic"):
            resample_causal_tf_complete(frame(base[[0, 2, 1, 3]]), "15min", "5min")


    def test_requires_integral_timeframe_ratio(self) -> None:
        index = pd.date_range(
        "2023-01-01 00:00:00", periods=12, freq="5min", tz="UTC"
        )
        with self.assertRaisesRegex(ValueError, "integer multiple"):
            resample_causal_tf_complete(frame(index), "15min", "7min")


    def test_rejects_misaligned_source_grid(self) -> None:
        index = pd.date_range(
        "2023-01-01 00:01:00", periods=6, freq="5min", tz="UTC"
        )
        with self.assertRaisesRegex(ValueError, "aligned"):
            resample_causal_tf_complete(frame(index), "15min", "5min")
