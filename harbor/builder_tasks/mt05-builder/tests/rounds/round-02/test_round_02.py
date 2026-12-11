from conftest import endpoint, request

def test_missing_path_is_404_without_endpoint_call():
    from router import Router, Route
    calls=[]
    async def ep(scope, receive, send): calls.append(1)
    result=request(Router([Route("/known", ep)]), "/missing")
    assert (result["status"], result["body"], calls) == (404, b"Not Found", [])
    assert len([m for m in result["messages"] if m["type"] == "http.response.start"]) == 1
