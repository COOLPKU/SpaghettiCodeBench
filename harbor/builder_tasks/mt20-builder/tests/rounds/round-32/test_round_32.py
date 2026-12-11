from types import SimpleNamespace

def test_round_32():
    import pytest
    from routekit import Response, adapt_response
    r=Response('x',201)
    assert adapt_response(r) is r and adapt_response('x') == Response('x')
    
    assert adapt_response(None) == Response(None)
