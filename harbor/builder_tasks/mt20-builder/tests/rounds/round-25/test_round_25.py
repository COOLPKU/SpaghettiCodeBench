from types import SimpleNamespace

def test_round_25():
    import pytest
    from routekit import bind_parameters, Route
    r=Route('/{id}','POST','m.f','m',('id',))
    assert bind_parameters(r, {'id':'path'}, {'id':'query','x':1}, {'id':'body','x':'body'}) == {'id':'path','x':'body'}
    
    assert bind_parameters(r, {'id':'path'}, {'x':1}, {'x':2})['x'] == 2
