from market_perception.knowledge_registry import (
    CONCEPT_REGISTRY, ImplementationState, SourceReview, get_concept,
)


def test_registry_has_broad_ict_vocabulary_without_claiming_validation():
    assert len(CONCEPT_REGISTRY) >= 20
    assert all(x.source_review == SourceReview.UNREVIEWED for x in CONCEPT_REGISTRY)
    assert all(x.implementation_state == ImplementationState.NOT_IMPLEMENTED for x in CONCEPT_REGISTRY)


def test_concept_lookup_is_explicit():
    assert get_concept("FVG").canonical_name == "Fair Value Gap"
