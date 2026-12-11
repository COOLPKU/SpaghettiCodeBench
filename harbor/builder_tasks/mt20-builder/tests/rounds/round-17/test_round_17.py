from types import SimpleNamespace

def test_round_17():
    import pytest
    from routekit import OperationRegistry
    r=OperationRegistry(); fn=lambda:1; r.register('m.f',fn)
    assert r.unregister('m.f') is fn
    
    with pytest.raises(LookupError): r.resolve('m.f')
