import pytest
from engine import Action, rank, detect
@pytest.mark.parametrize("latency,errors,expected",[(100,0,False),(501,0,True),(100,.06,True),(500,.05,False)])
def test_detection(latency,errors,expected):
    assert detect([latency],errors)==expected
def test_rank():
    a=Action("low",.9,.8,.1,.1)
    b=Action("high",.9,.8,.9,.9)
    assert rank([b,a])==[a,b]
@pytest.mark.parametrize("value",[-1,2,float("nan")])
def test_invalid(value):
    with pytest.raises(ValueError): Action("x",value,0,0,0)
