from trading_system.mizan_lang import (EpistemicState, compile_program,
                                       evaluate_concept, parse_source)

def ev(compiled, ctx):
    return evaluate_concept(compiled, "bullish_displacement", ctx)

def test_scenario_a_aligned(compiled, ctx_factory):
    e = ev(compiled, ctx_factory())
    assert e.state is EpistemicState.SUPPORTED
    assert "structural_impact" in e.supporting_evidence

def test_scenario_b_no_structural_impact(compiled, ctx_factory):
    e = ev(compiled, ctx_factory({"structural_impact": False}))
    assert e.state is not EpistemicState.SUPPORTED
    assert e.rule_results[0].truth.value == "FALSE"

def test_scenario_c_contradiction_visible(compiled, ctx_factory):
    e = ev(compiled, ctx_factory({"rapid_reversal": True}))
    assert e.state is EpistemicState.MIXED
    assert "rapid_reversal" in e.contradictory_evidence

def test_scenario_d_missing_context(compiled, ctx_factory):
    e = ev(compiled, ctx_factory({"context_available": "UNKNOWN"}))
    assert e.state is EpistemicState.UNKNOWN and e.unknown_condition_triggered

def test_scenario_e_unavailable(compiled, ctx_factory):
    e = ev(compiled, ctx_factory({"structural_impact": "UNAVAILABLE"}))
    assert e.state is EpistemicState.UNAVAILABLE
    assert "structural_impact" in e.unavailable_evidence

def test_scenario_f_same_move_different_context(compiled, ctx_factory):
    a = ev(compiled, ctx_factory())
    b = ev(compiled, ctx_factory({"structural_impact": False,
                                  "initiative_evidence": False}))
    assert a.state is not b.state

def test_identical_inputs_identical_outputs(compiled, ctx_factory):
    ctx = ctx_factory()
    assert ev(compiled, ctx) == ev(compiled, ctx)

def test_unknown_and_unavailable_distinguishable(compiled, ctx_factory):
    u = ev(compiled, ctx_factory({"structural_impact": "UNKNOWN",
                                  "context_available": "UNKNOWN"}))
    x = ev(compiled, ctx_factory({"structural_impact": "UNAVAILABLE"}))
    assert u.unknown_evidence and not u.unavailable_evidence
    assert x.unavailable_evidence and not x.unknown_evidence

def test_changing_mzn_changes_evaluation(compiled, ctx_factory):
    src = '''LANGUAGE MIZAN VERSION "0.1"
CONCEPT bullish_displacement VERSION "0.2" {
    INPUT directional_progress
    INPUT structural_impact
    INPUT initiative_evidence
    INPUT imbalance_evidence
    INPUT rapid_reversal
    INPUT context_available
    RULE candidate:
        WHEN directional_progress
    RULE contradicted:
        WHEN rapid_reversal
    UNKNOWN_IF context_available IS UNKNOWN
}'''
    modified = compile_program(parse_source(src))
    ctx = ctx_factory({"structural_impact": False})
    assert ev(compiled, ctx).state is not evaluate_concept(
        modified, "bullish_displacement", ctx).state
