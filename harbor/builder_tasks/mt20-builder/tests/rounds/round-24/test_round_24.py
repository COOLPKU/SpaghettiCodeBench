from types import SimpleNamespace

def test_round_24():
    import pytest
    from routekit import bind_parameters, Route
    r=Route('/x','GET','m.f','m')
    assert bind_parameters(r) == {}
    
    assert bind_parameters(r, {'secret':1}) == {}
