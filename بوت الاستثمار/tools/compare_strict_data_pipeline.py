"""Compare legacy and strict causal data pipelines on the same Spot window.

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


FLAG = "HALAL_SPOT_STRICT_DATA_PIPELINE"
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
    if mode == "strict":
        os.environ[FLAG] = "1"
    else:
        os.environ.pop(FLAG, None)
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


def main() -> int:
    legacy = run("legacy")
    strict = run("strict")
    os.environ.pop(FLAG, None)
    assert FLAG not in os.environ, "strict mode leaked into subsequent research runs"

    legacy_eq = legacy["equity"]["equity"].astype(float)
    strict_eq = strict["equity"]["equity"].astype(float)
    common = legacy_eq.index.intersection(strict_eq.index)
    if len(common):
        delta = (legacy_eq.loc[common] - strict_eq.loc[common]).abs()
        changed_equity_rows = int((delta > 1e-9).sum())
        max_abs_equity_delta = float(delta.max())
    else:
        changed_equity_rows = 0
        max_abs_equity_delta = None

    legacy_map = {trade_identity(t): t for t in legacy["trades"]}
    strict_map = {trade_identity(t): t for t in strict["trades"]}
    if len(legacy_map) != len(legacy["trades"]) or len(strict_map) != len(strict["trades"]):
        raise ValueError("trade identity collision; refine trade_identity before interpreting results")
    legacy_ids, strict_ids = set(legacy_map), set(strict_map)
    common_ids = legacy_ids & strict_ids
    changed_common = [
        identity for identity in sorted(common_ids)
        if trade_signature(legacy_map[identity]) != trade_signature(strict_map[identity])
    ]
    unchanged_common = len(common_ids) - len(changed_common)
    changed_summaries = []
    for identity in changed_common:
        changed_summaries.append({
            "identity": {
                "symbol": identity[0], "entry_time": identity[1],
                "exec_tf": identity[2], "entry_price": identity[3],
            },
            "legacy": trade_summary(legacy_map[identity]),
            "strict": trade_summary(strict_map[identity]),
        })

    payload = {
        "comparison_type": "LEGACY_VS_STRICT_DATA_PIPELINE",
        "profitability_claim": False,
        "period": {"start": START, "end_exclusive": END, "warmup_days": WARMUP_DAYS},
        "data_directory": DATA_DIR.as_posix(),
        "legacy": {k: v for k, v in legacy.items() if k not in {"trades", "trade_signatures", "equity"}},
        "strict": {k: v for k, v in strict.items() if k not in {"trades", "trade_signatures", "equity"}},
        "trade_books_identical": legacy["trade_signatures"] == strict["trade_signatures"],
        "trade_identity_comparison": {
            "legacy_only_entry_identities": len(legacy_ids - strict_ids),
            "strict_only_entry_identities": len(strict_ids - legacy_ids),
            "common_entry_identities": len(common_ids),
            "changed_common_trade_records": len(changed_common),
            "unchanged_common_trade_records": unchanged_common,
            "changed_common_trade_summaries": changed_summaries,
            "legacy_only_identities": [
                {"symbol": x[0], "entry_time": x[1], "exec_tf": x[2], "entry_price": x[3]}
                for x in sorted(legacy_ids - strict_ids)
            ],
            "strict_only_identities": [
                {"symbol": x[0], "entry_time": x[1], "exec_tf": x[2], "entry_price": x[3]}
                for x in sorted(strict_ids - legacy_ids)
            ],
        },
        "equity_common_rows": len(common),
        "equity_rows_changed_over_1e-9": changed_equity_rows,
        "max_absolute_equity_delta": max_abs_equity_delta,
        "legacy_only_equity_timestamps": len(legacy_eq.index.difference(strict_eq.index)),
        "strict_only_equity_timestamps": len(strict_eq.index.difference(legacy_eq.index)),
    }
    if not np.isfinite(payload["legacy"]["fees"]) or not np.isfinite(payload["strict"]["fees"]):
        raise ValueError("non-finite fees in comparison result")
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
