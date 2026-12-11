from types import SimpleNamespace

def test_round_12():
    import pytest
    from routekit import OperationRegistry
    r=OperationRegistry(); fn=lambda:1
    r.register('m.get', fn)
    assert r.operation_ids == ('m.get',)
    
    with pytest.raises(ValueError): r.register('m.get', fn)
