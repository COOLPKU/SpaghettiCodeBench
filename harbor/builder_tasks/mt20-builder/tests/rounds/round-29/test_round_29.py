from types import SimpleNamespace

def test_round_29():
    import pytest
    from routekit import Controller, OperationRegistry, Route
    r=OperationRegistry(); r.register('pets.show',lambda: 'ok')
    assert Controller(r).dispatch(Route('/','GET','show','pets')) == 'ok'
