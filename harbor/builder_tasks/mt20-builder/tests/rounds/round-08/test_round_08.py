from types import SimpleNamespace

def test_round_08():
    import pytest
    from routekit import resolve_many
    a = lambda: 1
    b = lambda: 2
    assert resolve_many([SimpleNamespace(operation_id='m.a'), SimpleNamespace(operation_id='m.b')], {'m': SimpleNamespace(a=a,b=b)}) == [a,b]
    
    assert resolve_many(iter(()), {}) == []
