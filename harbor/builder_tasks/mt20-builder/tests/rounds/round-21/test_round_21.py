from types import SimpleNamespace

def test_round_21():
    import pytest
    from routekit import Controller, OperationRegistry
    r=OperationRegistry(); c=Controller(r)
    assert c.registry is r
