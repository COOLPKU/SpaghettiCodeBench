from types import SimpleNamespace

def test_round_40():
    import pytest
    from routekit import resolve_relative
    fn=lambda:8
    assert resolve_relative('.pets.show','api',{'api.pets':SimpleNamespace(show=fn)})() == 8
    with pytest.raises(ModuleNotFoundError): resolve_relative('show','missing', {})
