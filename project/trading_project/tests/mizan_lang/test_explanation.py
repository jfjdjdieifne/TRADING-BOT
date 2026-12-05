from trading_system.mizan_lang import build_explanation, evaluate_concept

def test_explanation_matches_trace(compiled, ctx_factory):
    e = evaluate_concept(compiled, "bullish_displacement",
                         ctx_factory({"rapid_reversal": True}))
    x = build_explanation(e)
    text = x.render()
    for r in e.rule_results:
        assert r.name in text and r.truth.value in text
    assert "rapid_reversal" in text and e.state.value in text
    assert "not a prediction" in text

def test_explanation_never_invents(compiled, ctx_factory):
    e = evaluate_concept(compiled, "bullish_displacement", ctx_factory())
    text = build_explanation(e).render()
    assert "BUY" not in text
