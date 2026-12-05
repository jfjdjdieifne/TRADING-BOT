import sys
from pathlib import Path
import pytest
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from trading_system.mizan_lang import (build_evidence_context, compile_program,
                                       parse_file, parse_source)

EXAMPLE = ROOT / "examples" / "mizan" / "displacement.mzn"
BASE = {"directional_progress": True, "structural_impact": True,
        "initiative_evidence": True, "imbalance_evidence": True,
        "rapid_reversal": False, "context_available": True}

def make_context(overrides=None, drop=(), position=100):
    values = {**BASE, **(overrides or {})}
    items = []
    for name, v in values.items():
        if name in drop:
            continue
        if v == "UNKNOWN":
            items.append({"name": name, "status": "UNKNOWN"})
        elif v == "UNAVAILABLE":
            items.append({"name": name, "status": "UNAVAILABLE"})
        elif v == "CONFLICTED":
            items.append({"name": name, "status": "CONFLICTED", "value": True})
        else:
            items.append({"name": name, "value": v})
    return build_evidence_context("TEST", position, items)

@pytest.fixture(scope="session")
def compiled():
    return compile_program(parse_file(EXAMPLE))

@pytest.fixture()
def ctx_factory():
    return make_context
