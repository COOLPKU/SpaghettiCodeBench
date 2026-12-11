from types import SimpleNamespace

def test_round_31():
    import pytest
    from routekit import Response
    r=Response({'ok':True})
    assert r.status == 200 and r.body == {'ok':True}
    
    with pytest.raises(AttributeError): r.status = 404
