from types import SimpleNamespace

def test_round_23():
    import pytest
    from routekit import Route
    try: Route('/{id}','POST','m.f','m',('id','id'))
    except ValueError: pass
    else: raise AssertionError
