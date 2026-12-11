from types import SimpleNamespace

def test_round_18():
    import pytest
    from routekit import OperationRegistry
    r=OperationRegistry(); fn=lambda:3; r.register('pets.show',fn)
    assert r.resolve_operation(SimpleNamespace(operation_id='show',router_controller='pets')) is fn
    
    with pytest.raises(LookupError): r.resolve_operation(SimpleNamespace(operation_id='missing',router_controller='pets'))
