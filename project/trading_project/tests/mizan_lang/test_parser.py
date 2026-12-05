import pytest
from trading_system.mizan_lang import MizanParseError, parse_source

SRC = '''LANGUAGE MIZAN VERSION "0.1"
CONCEPT alpha VERSION "0.1" {
    DESCRIPTION """
    multi
    line text
    """
    INPUT a
    INPUT b
    RULE r1:
        WHEN a AND (b OR NOT a)
}
CONCEPT beta VERSION "0.2" {
    INPUT x
    RULE only:
        WHEN x
}
'''
def test_valid_concept_parses():
    p = parse_source(SRC)
    assert p.language == "MIZAN" and len(p.concepts) == 2
    assert p.concepts[0].rules[0].name == "r1"

def test_multiple_concepts_parse():
    assert [c.name for c in parse_source(SRC).concepts] == ["alpha", "beta"]

def test_invalid_syntax_rejected():
    with pytest.raises(MizanParseError):
        parse_source('LANGUAGE MIZAN VERSION "0.1"\nCONCEPT { INPUT a }')

def test_unsupported_operator_rejected():
    bad = SRC.replace("WHEN a AND (b OR NOT a)", "WHEN a XOR b")
    with pytest.raises(MizanParseError):
        parse_source(bad)

def test_source_location_retained():
    p = parse_source(SRC, source_name="t.mzn")
    assert p.concepts[0].location.source_name == "t.mzn"
    assert p.concepts[0].rules[0].location.line >= 8

def test_multiline_description_retained():
    d = parse_source(SRC).concepts[0].description.text
    assert "multi" in d and "line text" in d
