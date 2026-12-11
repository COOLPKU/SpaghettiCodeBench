from types import SimpleNamespace

def test_round_06():
    import pytest
    from routekit import resolve_from_fixtures
    fn = lambda: 7
    record = SimpleNamespace(operation_id='show', router_controller='pets')
    assert resolve_from_fixtures(record, {'pets': SimpleNamespace(show=fn)}) is fn
    
    with pytest.raises(ModuleNotFoundError): resolve_from_fixtures(SimpleNamespace(operation_id='missing.f'), {})
