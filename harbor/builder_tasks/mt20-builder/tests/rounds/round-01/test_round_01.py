from types import SimpleNamespace

def test_round_01():
    import pytest
    from routekit import resolve_operation_id
    assert resolve_operation_id(SimpleNamespace(operation_id='math.sqrt')) == 'math.sqrt'
    
    with pytest.raises(ValueError): resolve_operation_id(SimpleNamespace(operation_id=''))
