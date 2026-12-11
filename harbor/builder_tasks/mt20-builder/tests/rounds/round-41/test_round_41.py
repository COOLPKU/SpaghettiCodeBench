from types import SimpleNamespace

def test_round_41():
    import pytest
    from routekit import Controller, OperationRegistry, Route
    c=Controller(OperationRegistry()); b=Route('/b','GET','m.f','m'); a=Route('/a','POST','m.f','m'); c.add_route(b); c.add_route(a)
    assert c.routes == (a,b)
    
    assert c.routes == (a,b)
