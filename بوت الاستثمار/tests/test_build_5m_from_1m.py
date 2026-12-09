from __future__ import annotations

import csv
import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from build_5m_from_1m import OUT, read_1m, resolve_output_dir, to_5m  # noqa: E402


def write_1m_archive(root: Path, timestamps: list[str]) -> Path:
    path = root / "BTCUSDT" / "1m" / "2023" / "01" / "BTCUSDT_1m_2023-01.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["datetime_utc", "open", "high", "low", "close", "volume"])
        for i, timestamp in enumerate(timestamps):
            price = 100.0 + i
            writer.writerow([timestamp, price, price + 1, price - 1, price + 0.5, 1.0])
    return path


class Build5mStrictModeTests(unittest.TestCase):
    def test_strict_output_defaults_to_separate_archive_directory(self) -> None:
        self.assertEqual(resolve_output_dir(False), OUT)
        self.assertEqual(resolve_output_dir(True), OUT.parent / "binance_5m_strict")
        requested = Path("custom-output")
        self.assertEqual(resolve_output_dir(True, requested), requested)

    def test_strict_read_rejects_duplicate_minute_rows(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_1m_archive(root, [
                "2023-01-01 00:00:00",
                "2023-01-01 00:00:00",
            ])
            with self.assertRaisesRegex(ValueError, "duplicate 1m timestamps"):
                read_1m(root, "BTCUSDT", "2023-01", strict=True)
            # Legacy mode remains compatible.
            self.assertEqual(len(read_1m(root, "BTCUSDT", "2023-01")), 1)

    def test_strict_read_rejects_out_of_order_minute_rows(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_1m_archive(root, [
                "2023-01-01 00:01:00",
                "2023-01-01 00:00:00",
            ])
            with self.assertRaisesRegex(ValueError, "out of order"):
                read_1m(root, "BTCUSDT", "2023-01", strict=True)
            self.assertTrue(read_1m(root, "BTCUSDT", "2023-01").Datetime.is_monotonic_increasing)

    def test_strict_read_rejects_out_of_month_timestamps(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_1m_archive(root, ["2023-02-01 00:00:00"])
            with self.assertRaisesRegex(ValueError, "outside requested month"):
                read_1m(root, "BTCUSDT", "2023-01", strict=True)

    def test_strict_read_rejects_non_minute_aligned_timestamps(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_1m_archive(root, ["2023-01-01 00:00:30"])
            with self.assertRaisesRegex(ValueError, "not minute-aligned"):
                read_1m(root, "BTCUSDT", "2023-01", strict=True)

    def test_strict_5m_aggregation_excludes_partial_bins_without_filling(self) -> None:
        timestamps = pd.date_range(
            "2023-01-01 00:00:00", periods=10, freq="1min"
        ).delete(2)
        values = [100.0 + i for i in range(len(timestamps))]
        source = pd.DataFrame({
            "Datetime": timestamps,
            "Open": values,
            "High": [value + 1 for value in values],
            "Low": [value - 1 for value in values],
            "Close": [value + 0.5 for value in values],
            "Volume": [1.0] * len(values),
        })

        legacy = to_5m(source)
        strict = to_5m(source, require_complete=True)

        self.assertEqual(legacy["_n"].tolist(), [4, 5])
        self.assertEqual(strict["_n"].tolist(), [5])
        self.assertEqual(strict.index[0], pd.Timestamp("2023-01-01 00:05:00"))

    def test_strict_5m_aggregation_does_not_mutate_1m_source(self) -> None:
        timestamps = pd.date_range(
            "2023-01-01 00:00:00", periods=5, freq="1min"
        )
        values = [100.0 + i for i in range(len(timestamps))]
        source = pd.DataFrame({
            "Datetime": timestamps,
            "Open": values,
            "High": [value + 1 for value in values],
            "Low": [value - 1 for value in values],
            "Close": [value + 0.5 for value in values],
            "Volume": [1.0] * len(values),
        })
        original = source.copy(deep=True)
        to_5m(source, require_complete=True)
        pd.testing.assert_frame_equal(source, original)


if __name__ == "__main__":
    unittest.main()
