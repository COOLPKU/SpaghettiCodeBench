from types import SimpleNamespace

def test_round_38():
    import pytest
    from routekit import Route
    try: Route('/x','GET','m.f','m',('id',))
    except ValueError: pass
    else: raise AssertionError
