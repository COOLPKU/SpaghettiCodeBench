from types import SimpleNamespace

def test_round_07():
    import pytest
    from routekit import resolve_callable
    fn = lambda: 2
    assert resolve_callable(SimpleNamespace(operation_id='m.f'), {'m': SimpleNamespace(f=fn)}) is fn
    
    with pytest.raises(TypeError): resolve_callable(SimpleNamespace(operation_id='m.f'), {'m':SimpleNamespace(f=4)})
