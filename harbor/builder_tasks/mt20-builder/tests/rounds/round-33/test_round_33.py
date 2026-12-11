from types import SimpleNamespace

def test_round_33():
    import pytest
    from routekit import Controller, OperationRegistry, Route, Response
    r=OperationRegistry(); r.register('m.f',lambda: 'ok')
    assert Controller(r).dispatch_response(Route('/','GET','m.f','m')) == Response('ok')
