import pytest
from trading_system.mizan_lang import Truth, tri_and, tri_not, tri_or
T, F, U = Truth.TRUE, Truth.FALSE, Truth.UNKNOWN

@pytest.mark.parametrize("a,b,and_,or_", [
    (T,T,T,T),(T,F,F,T),(T,U,U,T),(F,U,F,U),(U,U,U,U),(F,F,F,F),(U,T,U,T)])
def test_truth_table(a,b,and_,or_):
    assert tri_and(a,b) is and_ and tri_or(a,b) is or_

@pytest.mark.parametrize("a,out", [(T,F),(F,T),(U,U)])
def test_not(a,out):
    assert tri_not(a) is out

def test_nested_and_unknown_propagation():
    assert tri_and(T, tri_or(F, U)) is U
    assert tri_and(F, tri_or(T, U)) is F
    assert tri_not(tri_and(U, T)) is U
    assert tri_and(F, U) is F
    assert tri_or(T, U) is T
