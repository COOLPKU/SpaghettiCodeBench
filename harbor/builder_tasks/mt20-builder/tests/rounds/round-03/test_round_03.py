from types import SimpleNamespace

def test_round_03():
    import pytest
    from routekit import split_operation_id
    assert split_operation_id('api.controllers.pets.show') == ('api.controllers.pets', 'show')
    
    with pytest.raises(ValueError): split_operation_id('bare')
