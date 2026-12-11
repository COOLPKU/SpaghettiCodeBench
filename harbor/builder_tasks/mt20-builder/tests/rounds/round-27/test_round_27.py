from types import SimpleNamespace

def test_round_27():
    import pytest
    from routekit import validate_binding
    def f(a): return a
    assert validate_binding(f, {'a':1}) == {'a':1}
    
    with pytest.raises(TypeError): validate_binding(f, {})
