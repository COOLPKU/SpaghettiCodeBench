from types import SimpleNamespace

def test_round_26():
    import pytest
    from routekit import bind_arguments
    def combine(a, /, b): return a+b
    assert bind_arguments(combine, {'a':2,'b':3}) == ((2,), {'b':3})
    
    with pytest.raises(TypeError): bind_arguments(combine, {'a':2})
