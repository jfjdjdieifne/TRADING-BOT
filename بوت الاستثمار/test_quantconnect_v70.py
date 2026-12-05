#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_quantconnect_v70.py -- local LEAN-stub tests for
quantconnect_v70_trap_skipper_turbo.py (run with the repo .venv):
1) classify_v70 spot cells from the v68/v70 forensic crosstab (14 cells)
2) full 1,623-trade class distribution == results/v70_sniper.json classes
3) CAPS70/SKIP70 coverage
4) shadow (0.0x) streak learning: stop-out -> streak+1, target -> reset
Also asserts the QC Free-tier file-size limit (< 32KB single file)."""
import sys, types, json
from datetime import timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
stub = types.ModuleType("AlgorithmImports")
class QCAlgorithm: pass
stub.QCAlgorithm = QCAlgorithm; stub.__all__ = ["QCAlgorithm", "timedelta"]; stub.timedelta = timedelta
sys.modules.setdefault("AlgorithmImports", stub)
sys.path.insert(0, str(HERE))
import importlib.util
spec = importlib.util.spec_from_file_location("qc70", HERE / "quantconnect_v70_trap_skipper_turbo.py")
qc = importlib.util.module_from_spec(spec); spec.loader.exec_module(qc)


def main():
    size = (HERE / "quantconnect_v70_trap_skipper_turbo.py").stat().st_size
    assert size < 32 * 1024, size
    cases = {(0.5, 0, 0): "ZERO_TRAP", (0.2, 1, 0): "NARROW_BASE", (0.2, 2, 0): "STOP_HUNT_TRAP",
             (0.2, 3, 1): "COIL_SNIPER", (0.2, 1, 2): "NARROW_BASE", (0.5, 1, 0): "B",
             (0.5, 1, 1): "STOP_HUNT_TRAP", (0.5, 1, 2): "SPRING_SNIPER", (0.5, 2, 0): "B",
             (0.5, 2, 1): "CAUTIOUS_B", (0.5, 2, 3): "STOP_HUNT_TRAP", (0.5, 3, 2): "A",
             (0.5, 4, 1): "A_PLUS", (0.29, 4, 0): "STOP_HUNT_TRAP"}
    for k, exp in cases.items():
        assert qc.classify_v70(*k) == exp, (k, exp)
    import lab_v67_shredder as L67
    from collections import Counter
    book = L67.with_streak(L67.load_book(L67.RES / "v65_champion43_book.csv"))
    cnt = Counter(qc.classify_v70(float(t.risk_pct), int(t.score), int(t.streak_at_entry))
                  for t in book.itertuples())
    ref = {k: v["n"] for k, v in json.loads((L67.RES / "v70_sniper.json").read_text())["classes"].items()}
    assert dict(cnt) == ref, (dict(cnt), ref)
    assert set(qc.CAPS70) == {"NARROW_BASE", "CAUTIOUS_B", "COIL_SNIPER", "B", "SPRING_SNIPER", "A", "A_PLUS"}
    algo = qc.K1Champion.__new__(qc.K1Champion)
    algo.streak = 0
    algo.shadow = {"sym": "BTCUSDT", "dir": 1, "entry": 100.0, "sl": 99.0, "risk": 1.0,
                   "target": 105.0, "grade": "ZERO_TRAP", "t0": None}
    class BL: l, h = 98.5, 100.5
    algo._manage_shadow("BTCUSDT", BL()); assert algo.streak == 1 and algo.shadow is None
    algo.shadow = {"sym": "BTCUSDT", "dir": 1, "entry": 100.0, "sl": 99.0, "risk": 1.0,
                   "target": 105.0, "grade": "STOP_HUNT_TRAP", "t0": None}
    class BW: l, h = 100.5, 105.5
    algo._manage_shadow("BTCUSDT", BW()); assert algo.streak == 0 and algo.shadow is None
    print(f"QC70 TESTS PASSED (file {size}B < 32KB; classes {dict(cnt)})")


if __name__ == "__main__":
    main()
