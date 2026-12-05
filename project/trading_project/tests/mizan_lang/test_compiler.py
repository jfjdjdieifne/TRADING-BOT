import re
from pathlib import Path
from trading_system.mizan_lang import compile_program, parse_file, parse_source

PKG = Path(__file__).resolve().parents[2] / "src" / "trading_system" / "mizan_lang"
EX = Path(__file__).resolve().parents[2] / "examples" / "mizan" / "displacement.mzn"

def test_deterministic_compilation_and_stable_ir():
    a = compile_program(parse_file(EX)); b = compile_program(parse_file(EX))
    assert a.canonical_json() == b.canonical_json() and a.digest() == b.digest()
    assert len(a.digest()) == 64

def test_no_dynamic_execution():
    src = "\n".join(p.read_text() for p in PKG.glob("*.py"))
    assert not re.search(r"(?<![\w.])eval\s*\(", src)
    assert not re.search(r"(?<![\w.])exec\s*\(", src)

def test_no_hardcoded_concept_in_compiler():
    src = (PKG / "compiler.py").read_text()
    assert "displacement" not in src.lower() and "bullish" not in src.lower()

def test_rule_dependencies_respected():
    c = compile_program(parse_file(EX)).concept("bullish_displacement")
    names = [r.name for r in c.rules]
    assert names.index("candidate") < names.index("strengthened")
    assert dict((r.name, r.depends_on) for r in c.rules)["strengthened"] == ("candidate",)
