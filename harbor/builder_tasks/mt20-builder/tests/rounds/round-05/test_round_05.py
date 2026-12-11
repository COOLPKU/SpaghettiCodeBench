from types import SimpleNamespace

def test_round_05():
    import pytest
    from routekit import attribute_from_module
    assert attribute_from_module(SimpleNamespace(show=3), 'show') == 3
    
    with pytest.raises(LookupError): attribute_from_module(SimpleNamespace(), 'missing')
