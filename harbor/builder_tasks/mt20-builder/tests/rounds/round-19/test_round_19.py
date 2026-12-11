from types import SimpleNamespace

def test_round_19():
    import pytest
    from routekit import Route
    r=Route('/pets/{id}','GET','pets.show','pets',('id',))
    assert r.path == '/pets/{id}' and r.method == 'GET'
    
    with pytest.raises(AttributeError): r.path = '/changed'
