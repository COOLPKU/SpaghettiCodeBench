from conftest import endpoint, request

def test_static_dispatch_calls_endpoint_once_and_captures_response():
    from router import Router, Route
    calls=[]
    async def ep(scope, receive, send):
        calls.append(scope["path"])
        await endpoint(b"up")(scope, receive, send)
    result=request(Router([Route("/health", ep)]), "/health")
    assert (result["status"], result["body"], calls) == (200, b"up", ["/health"])
