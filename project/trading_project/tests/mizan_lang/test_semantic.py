import pytest
from trading_system.mizan_lang import (MizanCompileError, compile_program,
                                       parse_source, validate_program)

def codes(src):
    return {d.code for d in validate_program(parse_source(src)).errors}

HEAD = 'LANGUAGE MIZAN VERSION "0.1"\nCONCEPT c VERSION "0.1" {\n'
def test_undefined_input_rejected():
    assert "UNDEFINED_IDENT" in codes(HEAD + " INPUT a\n RULE r:\n  WHEN missing\n}")

def test_undefined_rule_reference_rejected():
    assert "UNDEFINED_IDENT" in codes(HEAD + " INPUT a\n RULE r:\n  WHEN ghost\n}")

def test_cyclic_rule_dependency_rejected():
    src = HEAD + " INPUT a\n RULE x:\n  WHEN y\n RULE y:\n  WHEN x\n}"
    assert "RULE_CYCLE" in codes(src)
    with pytest.raises(MizanCompileError):
        compile_program(parse_source(src))

def test_invalid_relationship_rejected():
    src = HEAD + " INPUT a\n RELATION a RELEVANT_TO ghost\n RULE r:\n  WHEN a\n}"
    assert "BAD_RELATION_OPERAND" in codes(src)

def test_duplicate_identifiers_rejected():
    dup_concept = HEAD + " INPUT a\n RULE r:\n  WHEN a\n}\nCONCEPT c VERSION \"0.1\" {\n INPUT a\n RULE r:\n  WHEN a\n}"
    assert "DUP_CONCEPT" in codes(dup_concept)
    dup_rule = HEAD + " INPUT a\n RULE r:\n  WHEN a\n RULE r:\n  WHEN a\n}"
    assert "DUP_RULE" in codes(dup_rule)
    dup_input = HEAD + " INPUT a\n INPUT a\n RULE r:\n  WHEN a\n}"
    assert "DUP_INPUT" in codes(dup_input)

def test_invalid_version_rejected():
    assert "BAD_VERSION" in codes('LANGUAGE MIZAN VERSION "x"\nCONCEPT c VERSION "0.1" {\n INPUT a\n RULE r:\n  WHEN a\n}')
