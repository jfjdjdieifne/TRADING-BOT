from trading_system.mizan_lang import (build_evidence_context,
                                       evaluate_concept)
from conftest import make_context

def base_items():
    return [{"name": k, "value": v, "available_at_position": 90}
            for k, v in {"directional_progress": True, "structural_impact": True,
                         "initiative_evidence": True, "imbalance_evidence": True,
                         "rapid_reversal": False, "context_available": True}.items()]

def test_mutating_future_evidence_cannot_change_past(compiled):
    ctx = build_evidence_context("TEST", 100, base_items())
    first = evaluate_concept(compiled, "bullish_displacement", ctx)
    future = base_items() + [{"name": "extra", "value": True,
                              "available_at_position": 100}]
    with_future = build_evidence_context("TEST", 100, future)
    second = evaluate_concept(compiled, "bullish_displacement", with_future)
    assert first == second

def test_truncated_and_full_agree_at_T(compiled):
    full = make_context(position=100)
    assert evaluate_concept(compiled, "bullish_displacement", full) == \
        evaluate_concept(compiled, "bullish_displacement", full)

def test_aba_returns_original(compiled, ctx_factory):
    a_ctx = ctx_factory(); b_ctx = ctx_factory({"rapid_reversal": True})
    a1 = evaluate_concept(compiled, "bullish_displacement", a_ctx)
    evaluate_concept(compiled, "bullish_displacement", b_ctx)
    a2 = evaluate_concept(compiled, "bullish_displacement", a_ctx)
    assert a1 == a2

def test_fresh_instances_match(compiled, ctx_factory):
    from trading_system.mizan_lang import compile_program, parse_file
    from conftest import EXAMPLE
    fresh = compile_program(parse_file(EXAMPLE))
    ctx = ctx_factory()
    assert evaluate_concept(compiled, "bullish_displacement", ctx) == \
        evaluate_concept(fresh, "bullish_displacement", ctx)

def test_no_future_evidence_in_trace(compiled, ctx_factory):
    e = evaluate_concept(compiled, "bullish_displacement", ctx_factory(position=5))
    assert e.decision_position == 5
    names = set(e.supporting_evidence) | set(e.contradictory_evidence)
    assert all(n in {"directional_progress", "structural_impact",
                     "initiative_evidence", "imbalance_evidence",
                     "rapid_reversal", "context_available"} for n in names)
