from types import SimpleNamespace

def test_round_22():
    import pytest
    from routekit import bind_parameters, Route
    r=Route('/{id}','GET','m.f','m',('id',))
    assert bind_parameters(r, {'id':2,'extra':3}, {'q':4}) == {'id':2,'q':4}
