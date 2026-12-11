from types import SimpleNamespace

def test_round_37():
    import pytest
    from routekit import Controller, OperationRegistry, Route, Response
    r=OperationRegistry(); r.register('m.f',lambda:'ok'); c=Controller(r); c.add_route(Route('/x','GET','m.f','m'))
    assert c.dispatch_request('/x','get') == Response('ok')
    
    with pytest.raises(LookupError): c.dispatch_request('/missing','GET')
