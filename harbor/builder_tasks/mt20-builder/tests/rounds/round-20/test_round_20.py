from types import SimpleNamespace

def test_round_20():
    import pytest
    from routekit import Route
    r=Route('/x/{id}','get','m.f','m',['id'])
    assert r.method == 'GET' and r.path_parameters == ('id',)
