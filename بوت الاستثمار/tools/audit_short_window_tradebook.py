"""Short-window HALAL Spot trade-by-trade forensic audit.

This deliberately does NOT optimize strategy parameters or run the full history.
It runs a fixed 2-calendar-month window in legacy and strict data modes, then
exports every trade plus independent accounting, monthly, symbol, timeframe,
and exit-reason diagnostics. All results are simulated research evidence.
"""
from __future__ import annotations

import csv
import json
import os
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import strategy_v36_ict_champion as strategy  # noqa: E402

DATA_DIR = ROOT / "data" / "binance_5m"
START = os.getenv("HALAL_SPOT_AUDIT_START", "2023-03-01")
END = os.getenv("HALAL_SPOT_AUDIT_END", "2023-05-01")  # exclusive
WARMUP_DAYS = int(os.getenv("HALAL_SPOT_AUDIT_WARMUP_DAYS", "60"))
INITIAL_CASH = float(strategy.CAPITAL)
STRICT_FLAG = "HALAL_SPOT_STRICT_DATA_PIPELINE"
FLAT_FLAG = "HALAL_SPOT_EXCLUDE_ZERO_VOLUME_FLAT"
OUT = Path("spot-short-window-audit")


def _float(value: Any, default: float = 0.0) -> float:
    try:
        x = float(value)
        return x if np.isfinite(x) else default
    except (TypeError, ValueError):
        return default


def _parse_time(value: Any) -> pd.Timestamp | None:
    if value is None:
        return None
    try:
        t = pd.Timestamp(value)
        if t.tzinfo is None:
            t = t.tz_localize("UTC")
        return t.tz_convert("UTC")
    except Exception:
        return None


def _trade_row(t: dict[str, Any]) -> dict[str, Any]:
    pnl = _float(t.get("net_pnl"))
    entry = _parse_time(t.get("entry_time"))
    exit_ = _parse_time(t.get("exit_time"))
    holding_hours = ((exit_ - entry).total_seconds() / 3600
                     if entry is not None and exit_ is not None else None)
    row = dict(t)
    row["audit_pnl_sign"] = "WIN" if pnl > 1e-10 else (
        "LOSS" if pnl < -1e-10 else "FLAT")
    row["audit_holding_hours"] = holding_hours
    row["audit_class_consistent"] = (
        (t.get("class") in ("WIN", "SWIN") and pnl > 0)
        or (t.get("class") == "LOSS" and pnl < 0)
        or (t.get("class") == "BE" and abs(pnl) <= 1e-10)
        or t.get("class") not in ("WIN", "SWIN", "LOSS", "BE")
    )
    return row


def _group_stats(rows: list[dict[str, Any]], key: str) -> dict[str, Any]:
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        groups[str(row.get(key, "UNKNOWN"))].append(row)
    out = {}
    for name, items in sorted(groups.items()):
        pnls = [_float(x.get("net_pnl")) for x in items]
        gross_win = sum(x for x in pnls if x > 0)
        gross_loss = -sum(x for x in pnls if x < 0)
        out[name] = {
            "trades": len(items),
            "wins_by_net_pnl": sum(x > 1e-10 for x in pnls),
            "losses_by_net_pnl": sum(x < -1e-10 for x in pnls),
            "flats_by_net_pnl": sum(abs(x) <= 1e-10 for x in pnls),
            "net_pnl": round(sum(pnls), 8),
            "gross_profit": round(gross_win, 8),
            "gross_loss": round(gross_loss, 8),
            "profit_factor": round(gross_win / gross_loss, 8) if gross_loss else None,
            "avg_pnl": round(float(np.mean(pnls)), 8) if pnls else 0.0,
            "avg_R": round(float(np.mean([_float(x.get("R")) for x in items])), 8),
        }
    return out


def _metrics(result: dict[str, Any], mode: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    trades = [_trade_row(t) for t in result["trades"]]
    pnls = [_float(t.get("net_pnl")) for t in trades]
    wins = [x for x in pnls if x > 1e-10]
    losses = [x for x in pnls if x < -1e-10]
    eq = result["equity"]["equity"].astype(float).copy()
    pre_liquidation_mark = float(eq.iloc[-1]) if len(eq) else INITIAL_CASH
    final_cash = float(result["pool_cash_end"])

    # Equity marks are emitted BEFORE END_OF_DATA liquidation in run_backtest.
    # Report both values; never silently substitute one for the other.
    if len(eq):
        month_end = eq.resample("ME").last().dropna()
        if len(month_end):
            month_end.iloc[-1] = final_cash
        monthly_rows = []
        previous = INITIAL_CASH
        for ts, value in month_end.items():
            ret = (float(value) / previous - 1.0) * 100 if previous else 0.0
            monthly_rows.append({
                "month": ts.strftime("%Y-%m"),
                "month_end_equity_after_terminal_liquidation": round(float(value), 8),
                "monthly_return_pct": round(ret, 8),
            })
            previous = float(value)
        dd_series = pd.concat([
            pd.Series([INITIAL_CASH], index=[eq.index[0] - pd.Timedelta(nanoseconds=1)]),
            eq,
        ])
        peak = dd_series.cummax()
        dd = (dd_series / peak - 1.0) * 100.0
        max_dd = float(dd.min())
    else:
        monthly_rows = []
        max_dd = 0.0

    gross_profit = sum(wins)
    gross_loss = -sum(losses)
    class_counts: dict[str, int] = defaultdict(int)
    for t in trades:
        class_counts[str(t.get("class", "MISSING"))] += 1
    inconsistencies = [t for t in trades if not t["audit_class_consistent"]]
    equity_cash_gap = final_cash - pre_liquidation_mark
    metrics = {
        "mode": mode,
        "period_start": START,
        "period_end_exclusive": END,
        "warmup_days": WARMUP_DAYS,
        "initial_cash": INITIAL_CASH,
        "trade_count": len(trades),
        "wins_by_net_pnl": len(wins),
        "losses_by_net_pnl": len(losses),
        "flat_by_net_pnl": len(pnls) - len(wins) - len(losses),
        "win_rate_pct_excluding_flats": round(100 * len(wins) / max(len(wins) + len(losses), 1), 6),
        "win_rate_pct_all_trades": round(100 * len(wins) / max(len(trades), 1), 6),
        "strategy_class_counts": dict(sorted(class_counts.items())),
        "class_vs_net_pnl_inconsistencies": len(inconsistencies),
        "inconsistency_examples": inconsistencies[:20],
        "gross_profit": round(gross_profit, 8),
        "gross_loss": round(gross_loss, 8),
        "profit_factor_by_net_pnl": round(gross_profit / gross_loss, 8) if gross_loss else None,
        "net_trade_pnl_sum": round(sum(pnls), 8),
        "fees_reported": _float(result.get("fees")),
        "pre_liquidation_last_equity_mark": round(pre_liquidation_mark, 8),
        "post_liquidation_pool_cash": round(final_cash, 8),
        "terminal_liquidation_cash_minus_last_mark": round(equity_cash_gap, 8),
        "post_liquidation_net_pnl_vs_initial": round(final_cash - INITIAL_CASH, 8),
        "post_liquidation_return_pct": round(100 * (final_cash / INITIAL_CASH - 1), 8),
        "max_drawdown_pct_including_initial_cash": round(max_dd, 8),
        "profitable_months": sum(x["monthly_return_pct"] > 0 for x in monthly_rows),
        "losing_months": sum(x["monthly_return_pct"] < 0 for x in monthly_rows),
        "flat_months": sum(x["monthly_return_pct"] == 0 for x in monthly_rows),
        "monthly": monthly_rows,
        "by_symbol": _group_stats(trades, "symbol"),
        "by_exec_tf": _group_stats(trades, "exec_tf"),
        "by_exit_reason": _group_stats(trades, "exit_reason"),
        "by_strategy_class": _group_stats(trades, "class"),
        "symbols": result.get("symbols", []),
        "count_telemetry": result.get("count", {}),
    }
    return metrics, trades


def run_mode(mode: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    os.environ.pop(STRICT_FLAG, None)
    os.environ.pop(FLAT_FLAG, None)
    if mode == "strict":
        os.environ[STRICT_FLAG] = "1"
    elif mode != "legacy":
        raise ValueError(mode)
    print(f"[SHORT_AUDIT] mode={mode} {START}..{END} (exclusive)", flush=True)
    # run_backtest retains bars at its end timestamp, so pass the final
    # second before END to enforce the documented exclusive boundary.
    run_end_inclusive = (pd.Timestamp(END) - pd.Timedelta(seconds=1)).strftime("%Y-%m-%d %H:%M:%S")
    result = strategy.run_backtest(
        DATA_DIR, START, run_end_inclusive, warmup_days=WARMUP_DAYS,
        tag=f"short-forensic-{mode}",
    )
    return _metrics(result, mode)


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fields = sorted({k for row in rows for k in row})
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    if not DATA_DIR.exists():
        raise FileNotFoundError(DATA_DIR)
    start, end = pd.Timestamp(START), pd.Timestamp(END)
    if end <= start or (end - start).days > 100:
        raise ValueError("Short audit must cover 1-3 months and never exceed 100 days.")
    OUT.mkdir(parents=True, exist_ok=True)
    all_metrics = {}
    for mode in ("legacy", "strict"):
        metrics, trades = run_mode(mode)
        all_metrics[mode] = metrics
        write_csv(OUT / f"trades_{mode}.csv", trades)
        (OUT / f"trades_{mode}.json").write_text(
            json.dumps(trades, indent=2, sort_keys=True, default=str) + "\n",
            encoding="utf-8",
        )
        (OUT / f"summary_{mode}.json").write_text(
            json.dumps(metrics, indent=2, sort_keys=True, default=str) + "\n",
            encoding="utf-8",
        )
        (OUT / f"monthly_{mode}.csv").write_text(
            pd.DataFrame(metrics["monthly"]).to_csv(index=False),
            encoding="utf-8",
        )
    os.environ.pop(STRICT_FLAG, None)
    os.environ.pop(FLAT_FLAG, None)
    payload = {
        "study": "HALAL_SPOT_SHORT_WINDOW_TRADE_BY_TRADE_FORENSIC_AUDIT",
        "profitability_claim": False,
        "strategy_file": "strategy_v36_ict_champion.py",
        "modes": all_metrics,
        "guardrails": [
            "No strategy parameters were tuned.",
            "No full-history backtest was run.",
            "END_OF_DATA liquidation cash is reported separately from the last pre-liquidation equity mark.",
            "Win rate is calculated from actual net_pnl sign, with flat trades reported separately.",
            "Short-window results are diagnostic only and are not an out-of-sample profitability certification.",
        ],
    }
    (OUT / "short_window_forensic_summary.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True, default=str) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(payload, indent=2, sort_keys=True, default=str), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
