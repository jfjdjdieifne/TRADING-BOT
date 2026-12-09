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

    payload = {
        "comparison_type": "LEGACY_VS_STRICT_DATA_PIPELINE",
        "profitability_claim": False,
        "period": {"start": START, "end_exclusive": END, "warmup_days": WARMUP_DAYS},
        "data_directory": DATA_DIR.as_posix(),
        "legacy": {k: v for k, v in legacy.items() if k not in {"trades", "trade_signatures", "equity"}},
        "strict": {k: v for k, v in strict.items() if k not in {"trades", "trade_signatures", "equity"}},
        "trade_books_identical": legacy["trade_signatures"] == strict["trade_signatures"],
        "legacy_only_trade_signatures": sorted(set(legacy["trade_signatures"]) - set(strict["trade_signatures"])),
        "strict_only_trade_signatures": sorted(set(strict["trade_signatures"]) - set(legacy["trade_signatures"])),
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
