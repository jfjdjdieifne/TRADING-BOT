from __future__ import annotations

import csv
import gzip
import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from engine.causal_primitives import (  # noqa: E402
    load_asset_ohlcv,
    resample_causal_tf,
    resample_causal_tf_complete,
    zero_volume_flat_bar_mask,
)


def frame(index: pd.DatetimeIndex) -> pd.DataFrame:
    values = [100.0 + i for i in range(len(index))]
    return pd.DataFrame(
        {
            "Open": values,
            "High": [value + 1 for value in values],
            "Low": [value - 1 for value in values],
            "Close": [value + 0.5 for value in values],
        },
        index=index,
    )


def write_source_archive(path: Path, timestamps: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["Datetime", "Open", "High", "Low", "Close", "Volume"])
        for i, timestamp in enumerate(timestamps):
            price = 100.0 + i
            writer.writerow([timestamp, price, price + 1, price - 1, price + 0.5, 1.0])


class CompleteResamplingTests(unittest.TestCase):
    def test_strict_loader_rejects_duplicate_timestamps(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "BTCUSDT_5m"
            archive = root / "2023-01.csv.gz"
            write_source_archive(archive, [
                "2023-01-01 00:00:00+00:00",
                "2023-01-01 00:00:00+00:00",
            ])
            with self.assertRaisesRegex(ValueError, "duplicate source timestamps"):
                load_asset_ohlcv(root, strict_integrity=True)
            # Legacy mode remains backward-compatible and deduplicates.
            self.assertEqual(len(load_asset_ohlcv(root)), 1)

    def test_strict_loader_rejects_out_of_order_timestamps(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "BTCUSDT_5m"
            archive = root / "2023-01.csv.gz"
            write_source_archive(archive, [
                "2023-01-01 00:05:00+00:00",
                "2023-01-01 00:00:00+00:00",
            ])
            with self.assertRaisesRegex(ValueError, "out-of-order source timestamps"):
                load_asset_ohlcv(root, strict_integrity=True)
            # Legacy mode still sorts for existing callers.
            self.assertTrue(load_asset_ohlcv(root).index.is_monotonic_increasing)

    def test_strict_loader_checks_order_across_month_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "BTCUSDT_5m"
            write_source_archive(root / "2023-01.csv.gz", ["2023-01-01 00:05:00+00:00"])
            write_source_archive(root / "2023-02.csv.gz", ["2023-01-01 00:00:00+00:00"])
            with self.assertRaisesRegex(ValueError, "out-of-order source timestamps"):
                load_asset_ohlcv(root, strict_integrity=True)

    def test_drops_only_bins_with_missing_constituents(self) -> None:
        index = pd.date_range(
            "2023-03-24 12:00:00", periods=36, freq="5min", tz="UTC"
        ).delete(2)
        source = frame(index)
        original = source.copy(deep=True)

        legacy = resample_causal_tf(source, "15min")
        strict = resample_causal_tf_complete(source, "15min", "5min")

        # The legacy API remains unchanged and exposes the incomplete 12:00 bin.
        self.assertIn(pd.Timestamp("2023-03-24 12:15:00", tz="UTC"), legacy.index)
        # The opt-in API excludes it, while preserving later complete bins.
        self.assertNotIn(pd.Timestamp("2023-03-24 12:15:00", tz="UTC"), strict.index)
        self.assertIn(pd.Timestamp("2023-03-24 12:30:00", tz="UTC"), strict.index)
        self.assertEqual(len(strict), len(legacy) - 1)
        pd.testing.assert_frame_equal(source, original)

    def test_drops_partial_tail_without_filling(self) -> None:
        index = pd.date_range(
            "2023-01-01 00:00:00", periods=4, freq="5min", tz="UTC"
        )
        strict = resample_causal_tf_complete(frame(index), "15min", "5min")

        self.assertEqual(len(strict), 1)
        self.assertEqual(strict.index[0], pd.Timestamp("2023-01-01 00:15:00", tz="UTC"))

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

    def test_checks_alignment_on_utc_not_local_wall_clock(self) -> None:
        index = pd.date_range(
            "2023-01-01 00:00:00+00:02", periods=6, freq="5min"
        )
        with self.assertRaisesRegex(ValueError, "aligned"):
            resample_causal_tf_complete(frame(index), "15min", "5min")

    def test_accepts_non_utc_timezone_when_utc_grid_is_aligned(self) -> None:
        index = pd.date_range(
            "2023-01-01 00:00:00+02:00", periods=6, freq="5min"
        )
        strict = resample_causal_tf_complete(frame(index), "15min", "5min")
        self.assertEqual(len(strict), 2)
        self.assertEqual(str(strict.index.tz), "UTC")

    def test_resamples_on_utc_not_offset_local_boundaries(self) -> None:
        index = pd.date_range(
            "2023-01-01 00:00:00+00:05", periods=3, freq="5min"
        )
        strict = resample_causal_tf_complete(frame(index), "15min", "5min")
        self.assertTrue(strict.empty)

    def test_zero_volume_flat_mask_is_exact_and_source_preserving(self) -> None:
        index = pd.date_range(
            "2023-01-01 00:00:00", periods=3, freq="5min", tz="UTC"
        )
        source = pd.DataFrame({
            "Open": [100.0, 100.0, 100.0],
            "High": [100.0, 101.0, 100.0],
            "Low": [100.0, 99.0, 100.0],
            "Close": [100.0, 100.5, 100.0],
            "Volume": [0.0, 0.0, 1.0],
        }, index=index)
        original = source.copy(deep=True)

        mask = zero_volume_flat_bar_mask(source)

        self.assertEqual(mask.tolist(), [True, False, False])
        pd.testing.assert_frame_equal(source, original)

    def test_zero_volume_flat_mask_requires_volume_column(self) -> None:
        index = pd.date_range(
            "2023-01-01 00:00:00", periods=1, freq="5min", tz="UTC"
        )
        source = frame(index)
        with self.assertRaisesRegex(ValueError, "requires columns"):
            zero_volume_flat_bar_mask(source)

    def test_excluding_zero_volume_flat_rows_preserves_original_positions(self) -> None:
        index = pd.date_range(
            "2023-01-01 00:00:00", periods=6, freq="5min", tz="UTC"
        )
        source = frame(index)
        source["Volume"] = 1.0
        source.loc[index[1], ["Open", "High", "Low", "Close", "Volume"]] = [
            101.0, 101.0, 101.0, 101.0, 0.0
        ]
        original = source.copy(deep=True)

        inclusive = resample_causal_tf_complete(source, "15min", "5min")
        excluded = resample_causal_tf_complete(
            source, "15min", "5min", exclude_zero_volume_flat=True
        )

        self.assertEqual(len(inclusive), 2)
        self.assertEqual(len(excluded), 1)
        self.assertEqual(excluded.index[0], pd.Timestamp("2023-01-01 00:30:00", tz="UTC"))
        self.assertEqual(int(excluded.iloc[0]["first_1m_pos"]), 3)
        self.assertEqual(int(excluded.iloc[0]["last_1m_pos"]), 5)
        self.assertEqual(excluded.attrs["excluded_zero_volume_flat_rows"], 1)
        pd.testing.assert_frame_equal(source, original)

    def test_completed_bins_are_prefix_invariant(self) -> None:
        index = pd.date_range(
            "2023-01-01 00:00:00", periods=36, freq="5min", tz="UTC"
        )
        source = frame(index)
        cut = pd.Timestamp("2023-01-01 01:00:00", tz="UTC")
        prefix = source.loc[source.index < cut]

        full = resample_causal_tf_complete(source, "15min", "5min")
        truncated = resample_causal_tf_complete(prefix, "15min", "5min")

        pd.testing.assert_frame_equal(full.loc[:cut], truncated.loc[:cut])


if __name__ == "__main__":
    unittest.main()
