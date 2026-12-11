from conftest import endpoint, request

def test_implicit_options():
    from router import Router, Route
    calls=[]
    async def ep(scope, receive, send): calls.append(1); await endpoint()(scope,receive,send)
    result=request(Router([Route("/resource",ep,methods=["GET"]),Route("/resource",ep,methods=["POST"])]),"/resource","OPTIONS")
    assert result["status"] == 204 and result["headers"]["allow"] == "GET, HEAD, POST" and not calls
