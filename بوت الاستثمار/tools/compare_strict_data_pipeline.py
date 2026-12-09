"""Compare legacy, complete-HTF, and zero-volume-flat-filtered Spot pipelines.

This is a data-representation differential, not a profitability evaluation.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import strategy_v36_ict_champion as strategy  # noqa: E402


STRICT_FLAG = "HALAL_SPOT_STRICT_DATA_PIPELINE"
FLAT_FLAG = "HALAL_SPOT_EXCLUDE_ZERO_VOLUME_FLAT"
DATA_DIR = ROOT / "data" / "binance_5m"
START = "2023-03-01"
END = "2023-04-15"
WARMUP_DAYS = 60


def trade_signature(trade: dict[str, Any]) -> str:
    return json.dumps(trade, sort_keys=True, default=str, separators=(",", ":"))


def trade_identity(trade: dict[str, Any]) -> tuple[str, str, str, str]:
    """Entry identity avoids mutable HTF row indexes and downstream exits."""
    return (
        str(trade.get("symbol", "")),
        str(trade.get("entry_time", "")),
        str(trade.get("exec_tf", "")),
        str(trade.get("entry_price", "")),
    )


def trade_summary(trade: dict[str, Any]) -> dict[str, Any]:
    fields = (
        "entry_time", "exit_time", "exit_reason", "net_pnl", "R",
        "notional", "entry_price", "stop_price", "risk_pct",
    )
    return {field: trade.get(field) for field in fields}


def run(mode: str) -> dict[str, Any]:
    os.environ.pop(STRICT_FLAG, None)
    os.environ.pop(FLAT_FLAG, None)
    if mode in {"strict", "strict_zero_volume_flat"}:
        os.environ[STRICT_FLAG] = "1"
    if mode == "strict_zero_volume_flat":
        os.environ[FLAT_FLAG] = "1"
    elif mode not in {"legacy", "strict"}:
        raise ValueError(f"unknown pipeline mode: {mode}")

    result = strategy.run_backtest(
        DATA_DIR,
        START,
        END,
        warmup_days=WARMUP_DAYS,
        tag="data-pipeline-differential",
    )
    equity = result["equity"]
    equity_values = equity["equity"].astype(float) if not equity.empty else None
    return {
        "mode": mode,
        "trades": result["trades"],
        "trade_signatures": [trade_signature(t) for t in result["trades"]],
        "trade_count": len(result["trades"]),
        "equity": equity,
        "equity_rows": len(equity),
        "final_equity": float(equity_values.iloc[-1]) if equity_values is not None and len(equity_values) else None,
        "fees": float(result["fees"]),
        "pool_cash_end": float(result["pool_cash_end"]),
        "counts": result["count"],
    }


def compare_trade_books(left: dict[str, Any], right: dict[str, Any]) -> dict[str, Any]:
    left_map = {trade_identity(t): t for t in left["trades"]}
    right_map = {trade_identity(t): t for t in right["trades"]}
    if len(left_map) != len(left["trades"]) or len(right_map) != len(right["trades"]):
        raise ValueError("trade identity collision; refine trade_identity before interpreting results")
    left_ids, right_ids = set(left_map), set(right_map)
    common_ids = left_ids & right_ids
    changed = [
        identity for identity in sorted(common_ids)
        if trade_signature(left_map[identity]) != trade_signature(right_map[identity])
    ]
    summaries = []
    for identity in changed:
        summaries.append({
            "identity": {
                "symbol": identity[0], "entry_time": identity[1],
                "exec_tf": identity[2], "entry_price": identity[3],
            },
            left["mode"]: trade_summary(left_map[identity]),
            right["mode"]: trade_summary(right_map[identity]),
        })
    return {
        f"{left['mode']}_only_entry_identities": len(left_ids - right_ids),
        f"{right['mode']}_only_entry_identities": len(right_ids - left_ids),
        "common_entry_identities": len(common_ids),
        "changed_common_trade_records": len(changed),
        "unchanged_common_trade_records": len(common_ids) - len(changed),
        "changed_common_trade_summaries": summaries,
        f"{left['mode']}_only_identities": [
            {"symbol": x[0], "entry_time": x[1], "exec_tf": x[2], "entry_price": x[3]}
            for x in sorted(left_ids - right_ids)
        ],
        f"{right['mode']}_only_identities": [
            {"symbol": x[0], "entry_time": x[1], "exec_tf": x[2], "entry_price": x[3]}
            for x in sorted(right_ids - left_ids)
        ],
        "trade_books_identical": left["trade_signatures"] == right["trade_signatures"],
    }


def compare_equity(left: dict[str, Any], right: dict[str, Any]) -> dict[str, Any]:
    left_eq = left["equity"]["equity"].astype(float)
    right_eq = right["equity"]["equity"].astype(float)
    common = left_eq.index.intersection(right_eq.index)
    if len(common):
        delta = (left_eq.loc[common] - right_eq.loc[common]).abs()
        changed = int((delta > 1e-9).sum())
        maximum = float(delta.max())
    else:
        changed, maximum = 0, None
    return {
        "common_rows": len(common),
        "rows_changed_over_1e-9": changed,
        "max_absolute_equity_delta": maximum,
        f"{left['mode']}_only_timestamps": len(left_eq.index.difference(right_eq.index)),
        f"{right['mode']}_only_timestamps": len(right_eq.index.difference(left_eq.index)),
        "final_equity_delta_right_minus_left": (
            right["final_equity"] - left["final_equity"]
            if left["final_equity"] is not None and right["final_equity"] is not None else None
        ),
    }


def compact_result(result: dict[str, Any]) -> dict[str, Any]:
    return {
        key: value for key, value in result.items()
        if key not in {"trades", "trade_signatures", "equity"}
    }


def main() -> int:
    legacy = run("legacy")
    strict = run("strict")
    strict_flat = run("strict_zero_volume_flat")
    os.environ.pop(STRICT_FLAG, None)
    os.environ.pop(FLAT_FLAG, None)
    assert STRICT_FLAG not in os.environ and FLAT_FLAG not in os.environ, (
        "experimental pipeline flags leaked into subsequent research runs"
    )

    results = [legacy, strict, strict_flat]
    for result in results:
        if not np.isfinite(result["fees"]):
            raise ValueError(f"non-finite fees in {result['mode']} result")

    payload = {
        "comparison_type": "LEGACY_VS_STRICT_VS_ZERO_VOLUME_FLAT_FILTER",
        "profitability_claim": False,
        "period": {"start": START, "end_exclusive": END, "warmup_days": WARMUP_DAYS},
        "data_directory": DATA_DIR.as_posix(),
        "modes": {result["mode"]: compact_result(result) for result in results},
        "legacy_vs_strict": {
            "trade_identity": compare_trade_books(legacy, strict),
            "equity": compare_equity(legacy, strict),
        },
        "strict_vs_strict_zero_volume_flat": {
            "trade_identity": compare_trade_books(strict, strict_flat),
            "equity": compare_equity(strict, strict_flat),
        },
        "legacy_vs_strict_zero_volume_flat": {
            "trade_identity": compare_trade_books(legacy, strict_flat),
            "equity": compare_equity(legacy, strict_flat),
        },
    }
    output = Path("spot-data-audit-output")
    output.mkdir(parents=True, exist_ok=True)
    (output / "strict_pipeline_comparison.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True, default=str) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(payload, indent=2, sort_keys=True, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
