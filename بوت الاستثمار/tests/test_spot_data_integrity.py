from __future__ import annotations

import csv
import gzip
import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.audit_spot_data_integrity import audit_month_file, month_bounds, run_audit


def write_month_file(path: Path, month: str, count: int | None = None,
                     overrides: dict[int, tuple[float, float, float, float, float]] | None = None,
                     duplicate_at: int | None = None,
                     reverse_pair_at: int | None = None,
                     skip_indices: set[int] | None = None) -> None:
    start, end = month_bounds(month)
    expected = int((end - start).total_seconds() // 300)
    n = expected if count is None else count
    overrides = overrides or {}
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["Datetime", "Open", "High", "Low", "Close", "Volume"])
        previous = None
        for i in range(n):
            if skip_indices and i in skip_indices:
                continue
            ts = start + timedelta(minutes=5 * i)
            values = overrides.get(i, (100.0, 101.0, 99.0, 100.5, 1.0))
            row = [ts.strftime("%Y-%m-%d %H:%M:%S"), *values]
            if reverse_pair_at is not None and i == reverse_pair_at:
                row[0] = (ts + timedelta(minutes=5)).strftime("%Y-%m-%d %H:%M:%S")
            writer.writerow(row)
            previous = row
            if duplicate_at is not None and i == duplicate_at:
                writer.writerow(row)


class SpotDataIntegrityTests(unittest.TestCase):
    def test_complete_month_has_full_expected_grid_and_htf_bins(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "BTCUSDT_5m" / "2023-02.csv.gz"
            write_month_file(path, "2023-02")
            result = audit_month_file(path, "BTCUSDT", "2023-02")
            self.assertEqual(result["expected_rows"], 8064)
            self.assertEqual(result["observed_rows"], 8064)
            self.assertEqual(result["missing_expected_5m_slots"], 0)
            self.assertEqual(result["duplicate_timestamps"], 0)
            self.assertEqual(result["status"], "PASS")
            self.assertEqual(
                result["derived_timeframe_completeness"]["4h"]["partial_or_incomplete_bins"],
                0,
            )

    def test_duplicate_timestamp_is_not_silently_deduplicated(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "BTCUSDT_5m" / "2023-01.csv.gz"
            write_month_file(path, "2023-01", count=3, duplicate_at=1)
            result = audit_month_file(path, "BTCUSDT", "2023-01")
            self.assertEqual(result["observed_rows"], 4)
            self.assertEqual(result["duplicate_timestamps"], 1)
            self.assertIn("duplicate_timestamps", result["errors"])
            self.assertEqual(result["missing_expected_5m_slots"], 8928 - 3)

    def test_partial_htf_bar_is_reported_not_filled(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ETHUSDT_5m" / "2023-01.csv.gz"
            write_month_file(path, "2023-01", count=11)
            result = audit_month_file(path, "ETHUSDT", "2023-01")
            self.assertEqual(
                result["derived_timeframe_completeness"]["1h"]["partial_or_incomplete_bins"],
                1,
            )
            self.assertEqual(
                result["derived_timeframe_completeness"]["4h"]["partial_or_incomplete_bins"],
                1,
            )
            self.assertIn("incomplete_derived_timeframe_bins", result["errors"])

    def test_invalid_ohlc_and_zero_volume_are_separate_findings(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "SOLUSDT_5m" / "2023-01.csv.gz"
            write_month_file(
                path, "2023-01", count=1,
                overrides={0: (100.0, 98.0, 99.0, 100.5, 0.0)},
            )
            result = audit_month_file(path, "SOLUSDT", "2023-01")
            self.assertEqual(result["invalid_ohlc_envelopes"], 1)
            self.assertEqual(result["zero_volume_rows"], 1)
            self.assertEqual(result["zero_volume_rows_with_price_movement"], 1)
            self.assertIn("invalid_ohlc_envelopes", result["errors"])


    def test_missing_expected_month_file_fails_inventory_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = root / "data"
            output = root / "out"
            (data / "BTCUSDT_5m").mkdir(parents=True)
            result = run_audit(
                data, output,
                symbols=["BTCUSDT_5m"],
                months=["2023-01"],
                repo_root=root,
            )
            self.assertEqual(result["files_discovered"], 0)
            self.assertEqual(result["missing_expected_files"], ["BTCUSDT_5m/2023-01.csv.gz"])
            self.assertEqual(result["status"], "FAIL")

    def test_explicit_utc_offset_is_normalized_without_rewriting_source(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "BTCUSDT_5m" / "2023-01.csv.gz"
            path.parent.mkdir(parents=True, exist_ok=True)
            with gzip.open(path, "wt", encoding="utf-8", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(["Datetime", "Open", "High", "Low", "Close", "Volume"])
                writer.writerow(["2023-01-01 00:00:00+00:00", 100, 101, 99, 100, 1])
            result = audit_month_file(path, "BTCUSDT", "2023-01")
            self.assertEqual(result["first_timestamp_utc"], "2023-01-01T00:00:00+00:00")
            self.assertEqual(result["timestamp_encoding_counts"], {"OFFSET_AWARE": 1})
            self.assertEqual(result["timestamp_offset_counts"], {"+0000": 1})
            self.assertEqual(result["malformed_rows"], 0)

    def test_consecutive_identical_ohlcv_run_is_reported_with_bounds(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ETHUSDT_5m" / "2023-01.csv.gz"
            write_month_file(path, "2023-01", count=3)
            result = audit_month_file(path, "ETHUSDT", "2023-01")
            self.assertEqual(result["consecutive_identical_ohlcv_rows"], 2)
            self.assertEqual(len(result["consecutive_identical_ohlcv_runs"]), 1)
            run = result["consecutive_identical_ohlcv_runs"][0]
            self.assertEqual(run["row_count"], 3)
            self.assertEqual(run["start_utc"], "2023-01-01T00:00:00+00:00")
            self.assertEqual(run["end_utc"], "2023-01-01T00:10:00+00:00")

    def test_trailing_month_tail_is_partial_not_an_internal_gap(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "BTCUSDT_5m" / "2023-01.csv.gz"
            write_month_file(path, "2023-01", count=3)
            result = audit_month_file(path, "BTCUSDT", "2023-01")
            self.assertEqual(result["internal_missing_5m_slots"], 0)
            self.assertEqual(result["trailing_missing_5m_slots"], 8925)
            self.assertEqual(result["status"], "PARTIAL")

    def test_internal_missing_bar_is_a_hard_failure(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "BTCUSDT_5m" / "2023-01.csv.gz"
            write_month_file(path, "2023-01", count=4, skip_indices={2})
            result = audit_month_file(path, "BTCUSDT", "2023-01")
            self.assertEqual(result["internal_missing_5m_slots"], 1)
            self.assertEqual(result["trailing_missing_5m_slots"], 8924)
            self.assertEqual(result["status"], "FAIL")

    def test_verified_event_aligned_internal_gap_is_classified_not_filled(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "BTCUSDT_5m" / "2023-01.csv.gz"
            write_month_file(
                path, "2023-01", count=120, skip_indices={100},
                overrides={
                    99: (100.0, 100.0, 100.0, 100.0, 0.0),
                    110: (100.0, 100.0, 100.0, 100.0, 0.0),
                },
            )
            event_start = datetime(2023, 1, 1, 8, 15, tzinfo=timezone.utc)
            event_resume = datetime(2023, 1, 1, 8, 30, tzinfo=timezone.utc)
            result = audit_month_file(
                path, "BTCUSDT", "2023-01",
                event_windows=[{
                    "event_id": "TEST_VERIFIED_HALT",
                    "start": event_start,
                    "resume": event_resume,
                }],
            )
            self.assertEqual(result["missing_expected_5m_slots"], 8928 - 119)
            self.assertEqual(result["internal_missing_5m_slots"], 1)
            self.assertEqual(result["event_aligned_internal_missing_5m_slots"], 1)
            self.assertEqual(result["unclassified_internal_missing_5m_slots"], 0)
            self.assertEqual(result["matched_event_ids"], ["TEST_VERIFIED_HALT"])
            self.assertEqual(result["zero_volume_flat_rows"], 2)
            self.assertEqual(result["event_aligned_zero_volume_flat_rows"], 1)
            self.assertEqual(result["unclassified_zero_volume_flat_rows"], 1)
            self.assertEqual(result["status"], "PARTIAL")
            self.assertIn("internal_missing_expected_5m_slots", result["errors"])

    def test_run_audit_loads_event_ledger_and_keeps_gap_in_summary(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = root / "data"
            output = root / "out"
            path = data / "BTCUSDT_5m" / "2023-01.csv.gz"
            write_month_file(path, "2023-01", count=120, skip_indices={100})
            ledger = root / "events.json"
            ledger.write_text(json.dumps({
                "schema_version": "1.0.0",
                "records": [{
                    "event_id": "TEST_VERIFIED_HALT",
                    "event_start_utc": "2023-01-01T08:15:00Z",
                    "event_resume_utc": "2023-01-01T08:30:00Z",
                }],
            }), encoding="utf-8")
            summary = run_audit(
                data, output, symbols=["BTCUSDT_5m"], months=["2023-01"],
                repo_root=root, event_ledger_path=ledger,
            )
            self.assertEqual(summary["status"], "PARTIAL")
            self.assertEqual(summary["total_internal_missing_5m_slots"], 1)
            self.assertEqual(summary["total_event_aligned_internal_missing_5m_slots"], 1)
            self.assertEqual(summary["total_unclassified_internal_missing_5m_slots"], 0)
            self.assertEqual(summary["files_with_event_aligned_gaps"], 1)
            self.assertEqual(summary["files"][0]["missing_expected_5m_slots"], 8809)

if __name__ == "__main__":
    unittest.main()
