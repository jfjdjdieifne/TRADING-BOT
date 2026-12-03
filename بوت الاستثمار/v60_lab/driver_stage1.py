#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Stage-1 sequential driver (ONE heavy process): C1a plateau grid on IS,
D1 cooldown diagnostic, E1/H1/H4/H8 discovery on IS. All cells are
checkpointed by run_cell.py; rerunning resumes automatically."""
import subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PY = sys.executable
RC = str(HERE / "run_cell.py")


def cell(*args):
    print("CELL", " ".join(args), flush=True)
    subprocess.run([PY, "-u", RC, *args], check=False)


# RB reference cells (already-produced books are copied by run_cell SKIP
# only if present under the tag; here we just register the IS grid)
for tr in (2.5, 3.0, 3.5):
    for fl in (0.30, 0.40, 0.50, 0.60, 0.75):
        cell("--tag", f"C1A_IS_t{tr}_f{fl}", "--window", "IS",
             "--c1a", f"{tr}:{fl}")
cell("--tag", "D1_IS", "--window", "IS",
     "--globals", '{"PER_COIN_COOLDOWN": 0, "V57_MODE": "off"}')
cell("--tag", "D1_Bopen", "--window", "B_open",
     "--globals", '{"PER_COIN_COOLDOWN": 0, "V57_MODE": "off"}')
for k in (0.1, 0.2, 0.3):
    cell("--tag", f"E1_IS_k{int(k*100):03d}", "--window", "IS", "--e1", str(k))
for s in (2, 3):
    cell("--tag", f"H1_IS_seats{s}", "--window", "IS",
         "--globals", f'{{"MAX_OPEN_POSITIONS": {s}, "SLOTS": {s}}}')
for r in (2, 4, 6):
    cell("--tag", f"H4_IS_r{r}", "--window", "IS",
         "--globals", f'{{"SIZING": "dollarR", "FULL_100_DEPLOY": false, "DOLLAR_R_PCT": {r}}}')
cell("--tag", "H8_IS", "--window", "IS", "--data", "expanded14")
print("STAGE1 DONE", flush=True)
