from types import SimpleNamespace

def test_round_02():
    import pytest
    from routekit import qualify_operation_id
    assert qualify_operation_id(SimpleNamespace(operation_id='show', router_controller='pets')) == 'pets.show'
    assert qualify_operation_id(SimpleNamespace(operation_id='pets.show', router_controller='x')) == 'pets.show'
    
    assert qualify_operation_id(SimpleNamespace(operation_id='show',router_controller=None)) == 'show'
