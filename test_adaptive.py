import pytest
from adaptive import assess
def test_cold_start():
    assert not assess([],100,0)["incident"]
def test_critical_override():
    assert assess([600]*30,600,0)["incident"]
def test_adaptive():
    assert assess([100]*30,180,0)["adaptive"]
def test_normal():
    assert not assess([100]*30,110,0)["incident"]
def test_invalid():
    with pytest.raises(ValueError):
        assess([float("nan")]*20,100,0)
