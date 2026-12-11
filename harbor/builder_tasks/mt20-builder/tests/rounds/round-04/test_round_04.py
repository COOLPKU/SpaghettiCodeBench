from types import SimpleNamespace

def test_round_04():
    import pytest
    from routekit import module_from_fixtures
    fixture = object()
    assert module_from_fixtures('controllers.pets', {'controllers.pets': fixture}) is fixture
    
    with pytest.raises(ModuleNotFoundError): module_from_fixtures('absent', {})
