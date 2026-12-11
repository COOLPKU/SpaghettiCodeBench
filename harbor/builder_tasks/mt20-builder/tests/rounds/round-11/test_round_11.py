from types import SimpleNamespace

def test_round_11():
    import pytest
    from routekit import OperationRegistry
    r = OperationRegistry()
    assert r.operation_ids == ()
