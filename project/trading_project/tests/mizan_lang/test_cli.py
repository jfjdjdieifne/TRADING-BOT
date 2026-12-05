import json
from trading_system.mizan_lang.cli import main
from conftest import EXAMPLE

def test_cli_human(tmp_path):
    ev = tmp_path / "ev.json"
    ev.write_text(json.dumps({"symbol": "TEST", "decision_position": 100,
        "evidence": [{"name": "directional_progress", "value": True},
                     {"name": "structural_impact", "value": True},
                     {"name": "initiative_evidence", "value": True},
                     {"name": "imbalance_evidence", "value": True},
                     {"name": "rapid_reversal", "value": False},
                     {"name": "context_available", "value": True}]}))
    assert main([str(EXAMPLE), "--evidence", str(ev)]) == 0

def test_cli_json(tmp_path, capsys):
    assert main([str(EXAMPLE), "--json"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["concept"] == "bullish_displacement" and "state" in out

def test_cli_invalid_source(tmp_path):
    bad = tmp_path / "bad.mzn"; bad.write_text("not mizan at all")
    assert main([str(bad)]) == 2

def test_cli_missing_file():
    assert main(["/nonexistent/x.mzn"]) == 2
