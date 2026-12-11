from types import SimpleNamespace

def test_round_10():
    import pytest
    from routekit import resolve_operation
    assert resolve_operation(SimpleNamespace(operation_id='math.sqrt'), {}) (16) == 4
    
    with pytest.raises(TypeError): resolve_operation(SimpleNamespace(operation_id='math.pi'))
