from types import SimpleNamespace

def test_round_28():
    import pytest
    from routekit import Controller, OperationRegistry, Route
    r=OperationRegistry(); r.register('m.add',lambda a,b:a+b)
    c=Controller(r); route=Route('/','POST','m.add','m')
    assert c.dispatch(route, query={'a':2,'b':3}) == 5
    
    with pytest.raises(TypeError): c.dispatch(route, query={'a':2})
