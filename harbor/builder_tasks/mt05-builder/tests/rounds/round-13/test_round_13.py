from conftest import endpoint, request

def test_redirect_slash_preserves_query():
    from router import Router, Route
    calls=[]
    async def ep(scope,receive,send): calls.append(1); await endpoint()(scope,receive,send)
    result=request(Router([Route("/docs",ep)]),"/docs/",query_string=b"lang=en")
    assert result["status"] == 307 and result["headers"]["location"] == "/docs?lang=en" and not calls
