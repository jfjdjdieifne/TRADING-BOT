import dataclasses
import pytest
from trading_system.mizan_lang import (EvidenceContext, EvidenceItem,
                                       EvidenceStatus, MizanInputError,
                                       build_evidence_context)

def test_unknown_is_not_false():
    item = EvidenceItem("x", status=EvidenceStatus.UNKNOWN)
    assert item.value is None and item.status is EvidenceStatus.UNKNOWN

def test_unavailable_is_not_zero():
    item = EvidenceItem("x", status=EvidenceStatus.UNAVAILABLE)
    assert item.value is None and item.value != 0

def test_conflicted_preserved():
    item = EvidenceItem("x", value=True, status=EvidenceStatus.CONFLICTED)
    assert item.status is EvidenceStatus.CONFLICTED

def test_nonfinite_rejected():
    for bad in (float("inf"), float("nan")):
        with pytest.raises(MizanInputError):
            EvidenceItem("x", value=bad)

def test_future_evidence_rejected():
    item = EvidenceItem("x", value=True, available_at_position=11)
    with pytest.raises(MizanInputError):
        EvidenceContext(symbol="S", decision_position=10, evidence=(item,))

def test_exact_int_preserved_and_immutable():
    item = EvidenceItem("x", value=2**70)
    assert item.value == 2**70 and isinstance(item.value, int)
    with pytest.raises(dataclasses.FrozenInstanceError):
        item.value = 1

def test_invalid_type_rejected():
    with pytest.raises(MizanInputError):
        EvidenceItem("x", value=[1, 2])
