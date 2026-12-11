from types import SimpleNamespace

def test_round_34():
    import pytest
    from routekit import Controller, OperationRegistry, Route
    r=OperationRegistry(); r.register('m.f',lambda: 3); seen=[]
    c=Controller(r, adapter=lambda value: seen.append(value) or ('ok',value))
    assert c.dispatch_response(Route('/','GET','m.f','m')) == ('ok',3) and seen == [3]
