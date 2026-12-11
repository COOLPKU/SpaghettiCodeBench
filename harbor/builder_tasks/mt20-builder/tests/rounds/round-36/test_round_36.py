from types import SimpleNamespace

def test_round_36():
    import pytest
    from routekit import Controller, OperationRegistry, Route
    c=Controller(OperationRegistry()); r=Route('/x','GET','m.f','m'); c.add_route(r)
    assert c.routes == (r,)
    
    with pytest.raises(ValueError): c.add_route(r)
