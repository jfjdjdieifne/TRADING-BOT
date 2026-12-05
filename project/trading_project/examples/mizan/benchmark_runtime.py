#!/usr/bin/env python3
"""MIZAN V0.1 benchmark: compile once, evaluate a fixed in-memory context
N times. No network, no I/O in the evaluation path."""
from __future__ import annotations
import platform, statistics, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from trading_system.mizan_lang import (build_evidence_context, compile_program,
                                       evaluate_concept, parse_file)

def main(n: int = 5000) -> None:
    src = Path(__file__).with_name("displacement.mzn")
    t0 = time.perf_counter()
    compiled = compile_program(parse_file(src))
    compile_s = time.perf_counter() - t0
    ctx = build_evidence_context("TEST", 100, [
        {"name": "directional_progress", "value": True},
        {"name": "structural_impact", "value": True},
        {"name": "initiative_evidence", "value": True},
        {"name": "imbalance_evidence", "value": True},
        {"name": "rapid_reversal", "value": False},
        {"name": "context_available", "value": True},
    ])
    evaluate_concept(compiled, "bullish_displacement", ctx)  # warm-up
    times = []
    for _ in range(n):
        s = time.perf_counter()
        evaluate_concept(compiled, "bullish_displacement", ctx)
        times.append(time.perf_counter() - s)
    total = sum(times)
    print(f"environment: python {platform.python_version()} on {platform.platform()}")
    print(f"compile_time_s: {compile_s:.6f}")
    print(f"evaluations: {n}")
    print(f"total_eval_s: {total:.6f}")
    print(f"mean_eval_us: {statistics.mean(times)*1e6:.2f}")
    print(f"median_eval_us: {statistics.median(times)*1e6:.2f}")
    print(f"evaluations_per_second: {n/total:,.0f}")

if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 5000)
