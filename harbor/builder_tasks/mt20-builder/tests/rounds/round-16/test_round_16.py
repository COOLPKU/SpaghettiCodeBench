from types import SimpleNamespace

def test_round_16():
    import pytest
    from routekit import OperationRegistry
    r=OperationRegistry(); r.register('z.f',lambda:0); r.register('a.f',lambda:0)
    assert r.operation_ids == ('a.f','z.f')
