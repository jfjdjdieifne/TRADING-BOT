"""Full-history legacy vs strict Spot data-pipeline differential.

Research only. This is not an optimizer and makes no profitability claim.
Runs the same frozen v36 configuration twice over the available 2023-2026
archive, changing only the opt-in data representation mode.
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
END = "2026-11-22"  # exclusive; source archive currently ends 2026-11-21
WARMUP_DAYS = 60
INITIAL_CASH = float(strategy.CAPITAL)
if not np.isfinite(INITIAL_CASH) or INITIAL_CASH <= 0:
    raise ValueError(f"Invalid configured initial cash: {INITIAL_CASH!r}")


def identity(t: dict[str, Any]) -> tuple[str, str, str, str]:
    return (str(t.get("symbol", "")), str(t.get("entry_time", "")),
            str(t.get("exec_tf", "")), str(t.get("entry_price", "")))


def metrics(result: dict[str, Any]) -> dict[str, Any]:
    eq = result["equity"]["equity"].astype(float)
    trades = result["trades"]
    pnl = [float(t.get("net_pnl", 0.0)) for t in trades]
    gains = sum(x for x in pnl if x > 0)
    losses = -sum(x for x in pnl if x < 0)
    monthly = eq.resample("ME").last().dropna()
    monthly_ret = monthly.pct_change()
    if len(monthly_ret):
        monthly_ret.iloc[0] = monthly.iloc[0] / INITIAL_CASH - 1.0
    peak = eq.cummax()
    dd = (eq / peak - 1.0) * 100.0
    ordered = sorted(pnl, reverse=True)
    net = (float(eq.iloc[-1]) - INITIAL_CASH) if len(eq) else 0.0
    top10 = sum(x for x in ordered[:10] if x > 0)
    return {
        "initial_cash": INITIAL_CASH,
        "final_equity": float(eq.iloc[-1]) if len(eq) else INITIAL_CASH,
        "net_pnl": net,
        "return_pct": net / INITIAL_CASH * 100.0,
        "trade_count": len(trades),
        "positive_trades": sum(x > 0 for x in pnl),
        "negative_trades": sum(x < 0 for x in pnl),
        "zero_or_flat_trades": sum(x == 0 for x in pnl),
        "profit_factor": gains / losses if losses else None,
        "gross_profit": gains,
        "gross_loss": losses,
        "fees": float(result["fees"]),
        "max_drawdown_pct": float(dd.min()) if len(dd) else 0.0,
        "calendar_months": len(monthly),
        "profitable_months": int((monthly_ret > 0).sum()),
        "profitable_months_pct": (
            float((monthly_ret > 0).mean() * 100) if len(monthly_ret) else 0.0
        ),
        "median_monthly_return_pct": (
            float(monthly_ret.median() * 100) if len(monthly_ret) else 0.0
        ),
        "worst_month_pct": (
            float(monthly_ret.min() * 100) if len(monthly_ret) else 0.0
        ),
        "best_month_pct": (
            float(monthly_ret.max() * 100) if len(monthly_ret) else 0.0
        ),
        "top_10_positive_trade_pnl": top10,
        "top_10_share_of_net_pnl_pct": (
            top10 / net * 100.0 if net > 0 else None
        ),
        "equity_rows": len(eq),
        "pool_cash_end": float(result["pool_cash_end"]),
        "symbols": result["symbols"],
        "yearly_trade_counts": result["yearly"],
    }


def run(mode: str) -> dict[str, Any]:
    os.environ.pop(STRICT_FLAG, None)
    os.environ.pop(FLAT_FLAG, None)
    if mode == "strict":
        os.environ[STRICT_FLAG] = "1"
    elif mode != "legacy":
        raise ValueError(mode)
    print(f"[FULL_HISTORY] starting mode={mode} range={START}..{END}", flush=True)
    result = strategy.run_backtest(
        DATA_DIR, START, END, warmup_days=WARMUP_DAYS,
        tag=f"full-history-{mode}",
    )
    return {"mode": mode, "result": result, "metrics": metrics(result)}


def compare(left: dict[str, Any], right: dict[str, Any]) -> dict[str, Any]:
    a, b = left["result"]["trades"], right["result"]["trades"]
    amap, bmap = {identity(t): t for t in a}, {identity(t): t for t in b}
    if len(amap) != len(a) or len(bmap) != len(b):
        raise RuntimeError("Trade identity collision; comparison is unsafe.")
    common = set(amap) & set(bmap)
    changed = []
    for key in sorted(common):
        x, y = amap[key], bmap[key]
        if json.dumps(x, sort_keys=True, default=str) != json.dumps(
            y, sort_keys=True, default=str
        ):
            changed.append({
                "identity": key,
                "legacy": {k: x.get(k) for k in
                           ("exit_time", "exit_reason", "net_pnl", "R")},
                "strict": {k: y.get(k) for k in
                           ("exit_time", "exit_reason", "net_pnl", "R")},
            })
    ea = left["result"]["equity"]["equity"].astype(float)
    eb = right["result"]["equity"]["equity"].astype(float)
    idx = ea.index.intersection(eb.index)
    delta = (ea.loc[idx] - eb.loc[idx]).abs() if len(idx) else []
    return {
        "legacy_only_entries": len(set(amap) - set(bmap)),
        "strict_only_entries": len(set(bmap) - set(amap)),
        "common_entries": len(common),
        "changed_common_trade_records": len(changed),
        "unchanged_common_trade_records": len(common) - len(changed),
        "changed_trade_examples_first_100": changed[:100],
        "common_equity_timestamps": len(idx),
        "changed_common_equity_rows": (
            int((delta > 1e-9).sum()) if len(idx) else 0
        ),
        "max_abs_equity_delta": float(delta.max()) if len(idx) else None,
        "strict_minus_legacy_final_equity": (
            right["metrics"]["final_equity"] -
            left["metrics"]["final_equity"]
        ),
    }


def main() -> int:
    if not DATA_DIR.exists():
        raise FileNotFoundError(DATA_DIR)
    legacy = run("legacy")
    strict = run("strict")
    os.environ.pop(STRICT_FLAG, None)
    os.environ.pop(FLAT_FLAG, None)
    payload = {
        "study": "FULL_HISTORY_LEGACY_VS_STRICT_DATA_PIPELINE",
        "profitability_claim": False,
        "strategy_file": "strategy_v36_ict_champion.py",
        "start": START,
        "end_exclusive": END,
        "warmup_days": WARMUP_DAYS,
        "initial_cash": INITIAL_CASH,
        "data_directory": str(DATA_DIR),
        "legacy": legacy["metrics"],
        "strict": strict["metrics"],
        "differential": compare(legacy, strict),
        "limitations": [
            "This compares data representation, not strategy variants.",
            "The November 2026 source tail is incomplete after 2026-11-21.",
            "The first 60-day warm-up is limited by available source history.",
            "No live execution, queue, spread, or profitability certification.",
        ],
    }
    out = Path("spot-data-full-history-output")
    out.mkdir(parents=True, exist_ok=True)
    (out / "full_history_pipeline_comparison.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True, default=str) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(payload, indent=2, sort_keys=True, default=str), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
