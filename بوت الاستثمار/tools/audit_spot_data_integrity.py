#!/usr/bin/env python3
"""Read-only integrity audit for the tracked Binance Spot 5m monthly archives.

The source rows are UTC bar-open timestamps written by fetch_binance_5m.py.
This tool never repairs, sorts, deduplicates, fills, or rewrites source data.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import math
import subprocess
import sys
import zlib
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

INTERVAL = timedelta(minutes=5)
INTERVAL_SECONDS = 300
REQUIRED_COLUMNS = ("Datetime", "Open", "High", "Low", "Close", "Volume")
HTF_SECONDS = {"15m": 900, "30m": 1800, "1h": 3600, "4h": 14400}


def month_bounds(month: str) -> tuple[datetime, datetime]:
    start = datetime.strptime(month, "%Y-%m").replace(tzinfo=timezone.utc)
    if start.month == 12:
        end = start.replace(year=start.year + 1, month=1)
    else:
        end = start.replace(month=start.month + 1)
    return start, end


def git_blob_sha(path: Path, repo_root: Path) -> str | None:
    try:
        rel = path.resolve().relative_to(repo_root.resolve()).as_posix()
        result = subprocess.run(
            ["git", "rev-parse", f"HEAD:{rel}"],
            cwd=repo_root, check=True, capture_output=True, text=True,
        )
        return result.stdout.strip()
    except (ValueError, FileNotFoundError, subprocess.CalledProcessError):
        return None


def _parse_utc_open_time(raw: str) -> tuple[datetime, str, str]:
    # Current tracked archives contain ISO timestamps with an explicit +00:00
    # suffix. Some legacy fetcher outputs are naive UTC text. Preserve the
    # encoding as evidence, but compare all instants on the UTC time axis.
    parsed = datetime.fromisoformat(raw.strip().replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc), "NAIVE_UTC", "NAIVE"
    offset = parsed.strftime("%z") or "+0000"
    return parsed.astimezone(timezone.utc), "OFFSET_AWARE", offset


def audit_month_file(path: Path, symbol: str, month: str,
                     repo_root: Path | None = None,
                     event_windows: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    start, end = month_bounds(month)
    expected_count = int((end - start).total_seconds() // INTERVAL_SECONDS)
    sha = hashlib.sha256()
    with path.open("rb") as raw_file:
        for chunk in iter(lambda: raw_file.read(1024 * 1024), b""):
            sha.update(chunk)

    rows = 0
    malformed_rows = 0
    extra_field_rows = 0
    malformed_samples: list[dict[str, Any]] = []
    timestamp_encoding_counts: dict[str, int] = defaultdict(int)
    timestamp_offset_counts: dict[str, int] = defaultdict(int)
    invalid_ohlc_rows = 0
    invalid_volume_rows = 0
    non_finite_rows = 0
    non_positive_price_rows = 0
    zero_volume_rows = 0
    zero_volume_price_move_rows = 0
    duplicate_timestamps = 0
    duplicate_full_rows = 0
    out_of_order_rows = 0
    misaligned_timestamps = 0
    out_of_month_timestamps = 0
    timestamps: set[datetime] = set()
    previous_timestamp: datetime | None = None
    previous_values: tuple[float, ...] | None = None
    repeated_consecutive_rows = 0
    zero_volume_samples: list[dict[str, Any]] = []
    zero_volume_flat_timestamps: list[datetime] = []
    identical_run_samples: list[dict[str, Any]] = []
    identical_run_start: datetime | None = None
    identical_run_length = 1
    identical_run_values: tuple[float, ...] | None = None
    htf_members: dict[str, dict[datetime, set[datetime]]] = {
        name: defaultdict(set) for name in HTF_SECONDS
    }
    errors: list[str] = []
    header: list[str] | None = None
    first_timestamp: datetime | None = None
    last_timestamp: datetime | None = None

    try:
        with gzip.open(path, "rt", encoding="utf-8", newline="") as stream:
            reader = csv.DictReader(stream)
            header = list(reader.fieldnames or [])
            missing_columns = [c for c in REQUIRED_COLUMNS if c not in header]
            if missing_columns:
                errors.append("missing_columns:" + ",".join(missing_columns))
            if len(header) != len(set(header)):
                errors.append("duplicate_column_names")
            for record in reader:
                rows += 1
                if None in record:
                    extra_field_rows += 1
                    if len(malformed_samples) < 5:
                        malformed_samples.append({
                            "reason": "extra_csv_fields",
                            "extra_values": record.get(None),
                            "mapped_values": {k: record.get(k) for k in REQUIRED_COLUMNS},
                        })
                if any(record.get(c) is None for c in REQUIRED_COLUMNS):
                    malformed_rows += 1
                    if len(malformed_samples) < 5:
                        malformed_samples.append({
                            "reason": "missing_required_value",
                            "mapped_values": {k: record.get(k) for k in REQUIRED_COLUMNS},
                            "extra_values": record.get(None),
                        })
                    continue
                try:
                    timestamp, timestamp_encoding, timestamp_offset = _parse_utc_open_time(record["Datetime"])
                    values = tuple(float(record[c]) for c in REQUIRED_COLUMNS[1:])
                    timestamp_encoding_counts[timestamp_encoding] += 1
                    timestamp_offset_counts[timestamp_offset] += 1
                except (ValueError, TypeError, OverflowError) as exc:
                    malformed_rows += 1
                    if len(malformed_samples) < 5:
                        malformed_samples.append({
                            "reason": "parse_error",
                            "exception": type(exc).__name__,
                            "message": str(exc),
                            "mapped_values": {k: record.get(k) for k in REQUIRED_COLUMNS},
                        })
                    continue

                if first_timestamp is None:
                    first_timestamp = timestamp
                last_timestamp = timestamp

                if previous_timestamp is not None and timestamp < previous_timestamp:
                    out_of_order_rows += 1
                if timestamp in timestamps:
                    duplicate_timestamps += 1
                else:
                    timestamps.add(timestamp)
                if previous_timestamp == timestamp and previous_values == values:
                    duplicate_full_rows += 1
                if (
                    previous_timestamp is not None
                    and timestamp == previous_timestamp + INTERVAL
                    and previous_values == values
                ):
                    repeated_consecutive_rows += 1
                    if identical_run_length == 1:
                        identical_run_start = previous_timestamp
                        identical_run_values = values
                    identical_run_length += 1
                else:
                    if identical_run_length > 1 and len(identical_run_samples) < 20:
                        identical_run_samples.append({
                            "start_utc": identical_run_start.isoformat() if identical_run_start else None,
                            "end_utc": previous_timestamp.isoformat() if previous_timestamp else None,
                            "row_count": identical_run_length,
                            "ohlcv": list(identical_run_values or ()),
                        })
                    identical_run_start = timestamp
                    identical_run_length = 1
                    identical_run_values = values
                previous_timestamp, previous_values = timestamp, values

                if timestamp < start or timestamp >= end:
                    out_of_month_timestamps += 1
                if timestamp.second != 0 or timestamp.microsecond != 0 or (
                    timestamp.minute % 5 != 0
                ):
                    misaligned_timestamps += 1

                if not all(math.isfinite(v) for v in values):
                    non_finite_rows += 1
                    continue
                open_, high, low, close, volume = values
                if min(open_, high, low, close) <= 0:
                    non_positive_price_rows += 1
                if high < max(open_, close, low) or low > min(open_, close, high) or high < low:
                    invalid_ohlc_rows += 1
                if volume < 0:
                    invalid_volume_rows += 1
                if volume == 0:
                    zero_volume_rows += 1
                    if open_ == high == low == close:
                        zero_volume_flat_timestamps.append(timestamp)
                    if len(zero_volume_samples) < 20:
                        zero_volume_samples.append({
                            "timestamp_utc": timestamp.isoformat(),
                            "open": open_, "high": high, "low": low,
                            "close": close, "volume": volume,
                        })
                    if open_ != close or high != low:
                        zero_volume_price_move_rows += 1

                if start <= timestamp < end and timestamp.second == 0 and (
                    timestamp.minute % 5 == 0
                ):
                    epoch = int(timestamp.timestamp())
                    for name, seconds in HTF_SECONDS.items():
                        bucket_epoch = (epoch // seconds) * seconds
                        bucket = datetime.fromtimestamp(bucket_epoch, tz=timezone.utc)
                        htf_members[name][bucket].add(timestamp)

    except (OSError, EOFError, gzip.BadGzipFile, UnicodeDecodeError, zlib.error) as exc:
        errors.append(f"file_read_error:{type(exc).__name__}:{exc}")

    if identical_run_length > 1 and len(identical_run_samples) < 20:
        identical_run_samples.append({
            "start_utc": identical_run_start.isoformat() if identical_run_start else None,
            "end_utc": previous_timestamp.isoformat() if previous_timestamp else None,
            "row_count": identical_run_length,
            "ohlcv": list(identical_run_values or ()),
        })

    expected_timestamps = (
        start + i * INTERVAL for i in range(expected_count)
    )
    missing_count = 0
    leading_missing_count = 0
    trailing_missing_count = 0
    internal_missing_count = 0
    missing_samples: list[str] = []
    missing_timestamps: list[datetime] = []
    current_missing_run = 0
    longest_missing_run = 0
    for expected in expected_timestamps:
        if expected not in timestamps:
            missing_count += 1
            missing_timestamps.append(expected)
            if first_timestamp is None:
                internal_missing_count += 1
            elif expected < first_timestamp:
                leading_missing_count += 1
            elif last_timestamp is not None and expected > last_timestamp:
                trailing_missing_count += 1
            else:
                internal_missing_count += 1
            current_missing_run += 1
            if len(missing_samples) < 20:
                missing_samples.append(expected.isoformat())
        else:
            longest_missing_run = max(longest_missing_run, current_missing_run)
            current_missing_run = 0
    longest_missing_run = max(longest_missing_run, current_missing_run)

    event_windows = event_windows or []
    matched_event_ids: set[str] = set()
    event_aligned_missing_timestamps: list[datetime] = []
    for missing_timestamp in missing_timestamps:
        matches = [event for event in event_windows
                   if event["start"] <= missing_timestamp < event["resume"]]
        if matches:
            event_aligned_missing_timestamps.append(missing_timestamp)
            matched_event_ids.update(event["event_id"] for event in matches)
    event_aligned_internal_missing_count = sum(
        1 for timestamp in event_aligned_missing_timestamps
        if first_timestamp is not None and last_timestamp is not None
        and first_timestamp <= timestamp <= last_timestamp
    )
    unclassified_internal_missing_count = internal_missing_count - event_aligned_internal_missing_count
    event_aligned_zero_volume_flat_rows = sum(
        any(event["start"] <= timestamp < event["resume"] for event in event_windows)
        for timestamp in zero_volume_flat_timestamps
    )
    unclassified_zero_volume_flat_rows = (
        len(zero_volume_flat_timestamps) - event_aligned_zero_volume_flat_rows
    )

    partial_htf: dict[str, dict[str, Any]] = {}
    for name, seconds in HTF_SECONDS.items():
        required = seconds // INTERVAL_SECONDS
        groups = htf_members[name]
        partial = [
            (bucket, len(members)) for bucket, members in groups.items()
            if len(members) != required
        ]
        partial_htf[name] = {
            "expected_5m_constituents_per_bar": required,
            "observed_htf_bins": len(groups),
            "partial_or_incomplete_bins": len(partial),
            "examples": [
                {"bin_start_utc": bucket.isoformat(),
                 "observed_5m_constituents": count,
                 "missing_5m_constituents": required - count}
                for bucket, count in partial[:20]
            ],
        }

    if malformed_rows:
        errors.append("malformed_rows")
    if invalid_ohlc_rows:
        errors.append("invalid_ohlc_envelopes")
    if invalid_volume_rows:
        errors.append("negative_volume")
    if non_finite_rows:
        errors.append("non_finite_ohlcv")
    if non_positive_price_rows:
        errors.append("non_positive_ohlc")
    if duplicate_timestamps:
        errors.append("duplicate_timestamps")
    if out_of_order_rows:
        errors.append("out_of_order_rows")
    if misaligned_timestamps:
        errors.append("misaligned_timestamps")
    if out_of_month_timestamps:
        errors.append("out_of_month_timestamps")
    if internal_missing_count:
        errors.append("internal_missing_expected_5m_slots")
    if event_aligned_internal_missing_count:
        errors.append("event_aligned_internal_missing_slots")
    if unclassified_internal_missing_count:
        errors.append("unclassified_internal_missing_slots")
    if leading_missing_count or trailing_missing_count:
        errors.append("partial_month_coverage")
    has_partial_htf = any(v["partial_or_incomplete_bins"] for v in partial_htf.values())
    if has_partial_htf:
        errors.append("incomplete_derived_timeframe_bins")

    result = {
        "symbol": symbol,
        "month": month,
        "path": path.as_posix(),
        "compressed_bytes": path.stat().st_size if path.exists() else None,
        "sha256_compressed": sha.hexdigest(),
        "git_blob_sha": git_blob_sha(path, repo_root) if repo_root else None,
        "timestamp_contract": "Binance Spot 5m BAR-OPEN; ISO timestamps normalized to UTC for comparison, original encoding counted",
        "timestamp_encoding_counts": dict(timestamp_encoding_counts),
        "timestamp_offset_counts": dict(timestamp_offset_counts),
        "interval_seconds": INTERVAL_SECONDS,
        "header": header,
        "expected_rows": expected_count,
        "observed_rows": rows,
        "unique_timestamps": len(timestamps),
        "first_timestamp_utc": first_timestamp.isoformat() if first_timestamp else None,
        "last_timestamp_utc": last_timestamp.isoformat() if last_timestamp else None,
        "duplicate_timestamps": duplicate_timestamps,
        "duplicate_full_rows": duplicate_full_rows,
        "out_of_order_rows": out_of_order_rows,
        "misaligned_timestamps": misaligned_timestamps,
        "out_of_month_timestamps": out_of_month_timestamps,
        "missing_expected_5m_slots": missing_count,
        "leading_missing_5m_slots": leading_missing_count,
        "internal_missing_5m_slots": internal_missing_count,
        "event_aligned_internal_missing_5m_slots": event_aligned_internal_missing_count,
        "unclassified_internal_missing_5m_slots": unclassified_internal_missing_count,
        "matched_event_ids": sorted(matched_event_ids),
        "trailing_missing_5m_slots": trailing_missing_count,
        "longest_consecutive_missing_run": longest_missing_run,
        "missing_timestamp_examples": missing_samples,
        "malformed_rows": malformed_rows,
        "extra_csv_field_rows": extra_field_rows,
        "malformed_row_samples": malformed_samples,
        "invalid_ohlc_envelopes": invalid_ohlc_rows,
        "non_finite_rows": non_finite_rows,
        "non_positive_price_rows": non_positive_price_rows,
        "negative_volume_rows": invalid_volume_rows,
        "zero_volume_rows": zero_volume_rows,
        "zero_volume_flat_rows": len(zero_volume_flat_timestamps),
        "event_aligned_zero_volume_flat_rows": event_aligned_zero_volume_flat_rows,
        "unclassified_zero_volume_flat_rows": unclassified_zero_volume_flat_rows,
        "zero_volume_rows_with_price_movement": zero_volume_price_move_rows,
        "consecutive_identical_ohlcv_rows": repeated_consecutive_rows,
        "consecutive_identical_ohlcv_runs": identical_run_samples,
        "zero_volume_samples": zero_volume_samples,
        "derived_timeframe_completeness": partial_htf,
        "errors": sorted(set(errors)),
        "status": (
            "FAIL" if any(e not in {
                "partial_month_coverage", "incomplete_derived_timeframe_bins",
                "internal_missing_expected_5m_slots", "event_aligned_internal_missing_slots",
            } for e in errors) or unclassified_internal_missing_count > 0
            else "PARTIAL" if leading_missing_count or trailing_missing_count
            or has_partial_htf or event_aligned_internal_missing_count
            else "PASS"
        ),
    }
    return result


def discover_month_files(data_dir: Path, symbols: list[str] | None,
                         months: list[str] | None) -> list[tuple[str, str, Path]]:
    selected_symbols = symbols or sorted(
        p.name for p in data_dir.glob("*_5m") if p.is_dir()
    )
    found: list[tuple[str, str, Path]] = []
    for symbol_dir in selected_symbols:
        directory = data_dir / symbol_dir
        for path in sorted(directory.glob("*.csv.gz")):
            month = path.name.removesuffix(".csv.gz")
            if months is None or month in months:
                found.append((symbol_dir.removesuffix("_5m"), month, path))
    return found


def load_event_windows(path: Path | None) -> list[dict[str, Any]]:
    """Load retrospective venue-event windows for data-gap classification only."""
    if path is None:
        return []
    payload = json.loads(path.read_text(encoding="utf-8"))
    records = payload.get("records")
    if not isinstance(records, list):
        raise ValueError("event ledger must contain a records list")
    windows = []
    for record in records:
        start = datetime.fromisoformat(record["event_start_utc"].replace("Z", "+00:00"))
        resume = datetime.fromisoformat(record["event_resume_utc"].replace("Z", "+00:00"))
        if start.tzinfo is None or resume.tzinfo is None or resume <= start:
            raise ValueError(f"invalid UTC event window: {record['event_id']}")
        windows.append({"event_id": record["event_id"],
                        "start": start.astimezone(timezone.utc),
                        "resume": resume.astimezone(timezone.utc)})
    return windows


def run_audit(data_dir: Path, output_dir: Path, symbols: list[str] | None = None,
              months: list[str] | None = None, repo_root: Path | None = None,
              event_ledger_path: Path | None = None) -> dict[str, Any]:
    files = discover_month_files(data_dir, symbols, months)
    event_windows = load_event_windows(event_ledger_path)
    results = [
        audit_month_file(path, symbol, month, repo_root=repo_root,
                         event_windows=event_windows)
        for symbol, month, path in files
    ]
    discovered_symbols = sorted({symbol for symbol, _, _ in files})
    discovered_months = sorted({month for _, month, _ in files})
    expected_pairs = (
        len(symbols) * len(months) if symbols is not None and months is not None
        else None
    )
    missing_expected_files: list[str] = []
    if symbols is not None and months is not None:
        present = {(r["symbol"] + "_5m", r["month"]) for r in results}
        missing_expected_files = [
            f"{symbol}/{month}.csv.gz"
            for symbol in symbols for month in months
            if (symbol, month) not in present
        ]
    failed = [r for r in results if r["status"] == "FAIL"]
    partial = [r for r in results if r["status"] == "PARTIAL"]
    summary = {
        "audit_version": "1.1.0",
        "read_only": True,
        "source_contract": "Binance Spot monthly 5m klines; UTC bar-open timestamps",
        "data_directory": data_dir.as_posix(),
        "files_discovered": len(files),
        "expected_symbol_month_pairs_when_explicit": expected_pairs,
        "symbols_discovered": discovered_symbols,
        "months_discovered": discovered_months,
        "files_failed": len(failed),
        "files_passed": sum(r["status"] == "PASS" for r in results),
        "files_partial": len(partial),
        "missing_expected_files": missing_expected_files,
        "total_observed_rows": sum(r["observed_rows"] for r in results),
        "total_missing_expected_5m_slots": sum(r["missing_expected_5m_slots"] for r in results),
        "total_internal_missing_5m_slots": sum(r["internal_missing_5m_slots"] for r in results),
        "total_event_aligned_internal_missing_5m_slots": sum(r["event_aligned_internal_missing_5m_slots"] for r in results),
        "total_unclassified_internal_missing_5m_slots": sum(r["unclassified_internal_missing_5m_slots"] for r in results),
        "total_event_aligned_zero_volume_flat_rows": sum(r["event_aligned_zero_volume_flat_rows"] for r in results),
        "total_unclassified_zero_volume_flat_rows": sum(r["unclassified_zero_volume_flat_rows"] for r in results),
        "files_with_event_aligned_gaps": sum(bool(r["matched_event_ids"]) for r in results),
        "event_ledger_path": event_ledger_path.as_posix() if event_ledger_path else None,
        "total_leading_missing_5m_slots": sum(r["leading_missing_5m_slots"] for r in results),
        "total_trailing_missing_5m_slots": sum(r["trailing_missing_5m_slots"] for r in results),
        "total_duplicate_timestamps": sum(r["duplicate_timestamps"] for r in results),
        "total_invalid_ohlc_rows": sum(r["invalid_ohlc_envelopes"] for r in results),
        "total_zero_volume_rows": sum(r["zero_volume_rows"] for r in results),
        "total_zero_volume_flat_rows": sum(r["zero_volume_flat_rows"] for r in results),
        "total_consecutive_identical_ohlcv_rows": sum(r["consecutive_identical_ohlcv_rows"] for r in results),
        "files": results,
        "status": "FAIL" if failed or missing_expected_files else "PARTIAL" if partial else "PASS",
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / "spot_data_integrity_report.json"
    report_path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    manifest_path = output_dir / "spot_data_integrity_manifest.sha256"
    manifest_path.write_text(
        "".join(
            f"{r['sha256_compressed']}  {r['path']}  git_blob={r['git_blob_sha'] or 'UNAVAILABLE'}\n"
            for r in results
        ),
        encoding="utf-8",
    )
    lines = [
        "# HALAL Spot data integrity audit",
        "",
        f"- Status: **{summary['status']}**",
        f"- Files discovered: {summary['files_discovered']}",
        f"- Files passed: {summary['files_passed']}",
        f"- Files failed: {summary['files_failed']}",
        f"- Files partial: {summary['files_partial']}",
        f"- Expected files missing: {len(summary['missing_expected_files'])}",
        f"- Observed rows: {summary['total_observed_rows']}",
        f"- Missing expected 5m slots: {summary['total_missing_expected_5m_slots']}",
        f"- Internal missing slots: {summary['total_internal_missing_5m_slots']}",
        f"- Event-aligned internal missing slots: {summary['total_event_aligned_internal_missing_5m_slots']}",
        f"- Unclassified internal missing slots: {summary['total_unclassified_internal_missing_5m_slots']}",
        f"- Event-aligned zero-volume flat rows: {summary['total_event_aligned_zero_volume_flat_rows']}",
        f"- Unclassified zero-volume flat rows: {summary['total_unclassified_zero_volume_flat_rows']}",
        f"- Files with event-aligned gaps: {summary['files_with_event_aligned_gaps']}",
        f"- Leading missing slots: {summary['total_leading_missing_5m_slots']}",
        f"- Trailing missing slots: {summary['total_trailing_missing_5m_slots']}",
        f"- Duplicate timestamps: {summary['total_duplicate_timestamps']}",
        f"- Invalid OHLC rows: {summary['total_invalid_ohlc_rows']}",
        f"- Zero-volume rows: {summary['total_zero_volume_rows']}",
        f"- Zero-volume flat rows: {summary['total_zero_volume_flat_rows']}",
        f"- Event-aligned zero-volume flat rows: {summary['total_event_aligned_zero_volume_flat_rows']}",
        f"- Consecutive identical OHLCV rows after first: {summary['total_consecutive_identical_ohlcv_rows']}",
        "",
        "| Symbol | Month | Rows / expected | Missing 5m (internal / trailing) | Duplicate | Partial 4h bins | Status |",
        "|---|---|---:|---:|---:|---:|---|",
    ]
    for r in results:
        partial_4h = r["derived_timeframe_completeness"]["4h"]["partial_or_incomplete_bins"]
        lines.append(
            f"| {r['symbol']} | {r['month']} | {r['observed_rows']} / {r['expected_rows']} "
            f"| {r['missing_expected_5m_slots']} ({r['internal_missing_5m_slots']} / {r['trailing_missing_5m_slots']}) | {r['duplicate_timestamps']} "
            f"| {partial_4h} | {r['status']} |"
        )
    (output_dir / "spot_data_integrity_summary.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )
    return summary


def main(argv: list[str] | None = None) -> int:
    here = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=here.parent / "data" / "binance_5m")
    parser.add_argument("--output-dir", type=Path, default=Path("spot-data-audit-output"))
    parser.add_argument("--symbols", nargs="*")
    parser.add_argument("--months", nargs="*")
    parser.add_argument("--event-ledger", type=Path, default=None,
                        help="retrospective event ledger used only to classify observed gaps")
    args = parser.parse_args(argv)
    repo_root = Path.cwd()
    result = run_audit(args.data_dir, args.output_dir, args.symbols, args.months, repo_root,
                       event_ledger_path=args.event_ledger)
    print(json.dumps({k: v for k, v in result.items() if k != "files"}, indent=2))
    return 1 if result["status"] == "FAIL" else 0


if __name__ == "__main__":
    sys.exit(main())
