from types import SimpleNamespace

def test_round_09():
    import pytest
    from routekit import resolve_standard_module
    assert resolve_standard_module('math').sqrt(9) == 3
    
    with pytest.raises(ModuleNotFoundError): resolve_standard_module('os')
