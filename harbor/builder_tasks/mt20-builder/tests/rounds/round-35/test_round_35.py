from types import SimpleNamespace

def test_round_35():
    import pytest
    from routekit import adapt_response, Response
    assert adapt_response(('created',201)) == Response('created',201)
    assert adapt_response(['a',201]) == Response(['a',201])
    assert adapt_response(('a',True)) == Response(('a',True))
