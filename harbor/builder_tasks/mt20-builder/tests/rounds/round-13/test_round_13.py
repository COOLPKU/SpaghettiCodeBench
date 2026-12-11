from types import SimpleNamespace

def test_round_13():
    import pytest
    from routekit import OperationRegistry
    r=OperationRegistry(); fn=lambda:4; r.register('m.f',fn)
    assert r.resolve('m.f') is fn
    
    with pytest.raises(LookupError): r.resolve('missing')
