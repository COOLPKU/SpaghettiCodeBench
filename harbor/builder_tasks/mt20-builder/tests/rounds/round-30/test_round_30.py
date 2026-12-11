from types import SimpleNamespace

def test_round_30():
    import pytest
    from routekit import Controller, OperationRegistry, Route
    r=OperationRegistry(); r.register('m.f',lambda:'called'); c=Controller(r)
    try: c.dispatch(Route('/','GET','m.f','m'), method='POST')
    except LookupError: pass
    else: raise AssertionError
    
    assert c.dispatch(Route('/','GET','m.f','m'), method='get') == 'called'
