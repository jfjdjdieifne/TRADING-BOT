from trading_system.mizan_lang import ConceptDraft, validate_concept_draft

def test_complete_draft_ok():
    d = ConceptDraft(name="x", natural_language_description="desc",
                     declared_inputs=("a",),
                     proposed_rules=(("r", "a holds"),))
    assert validate_concept_draft(d).ok

def test_prose_only_not_executable():
    d = ConceptDraft(name="x", natural_language_description="price goes up a lot")
    r = validate_concept_draft(d)
    assert not r.ok and r.missing_definitions

def test_unresolved_questions_reported():
    d = ConceptDraft(name="x", natural_language_description="d",
                     declared_inputs=("a",), proposed_rules=(("r", "a"),),
                     unresolved_questions=("what counts as large?",))
    r = validate_concept_draft(d)
    assert not r.ok and "what counts as large?" in r.unresolved_ambiguities
