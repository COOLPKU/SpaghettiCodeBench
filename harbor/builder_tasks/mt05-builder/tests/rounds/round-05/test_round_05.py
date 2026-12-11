from conftest import endpoint, request

def test_integer_converter_and_miss():
    from router import Router, Route
    seen=[]
    async def ep(scope, receive, send): seen.append(scope["path_params"]["item_id"]); await endpoint()(scope, receive, send)
    router=Router([Route("/items/{item_id:int}", ep)])
    assert request(router, "/items/12")["status"] == 200 and seen == [12]
    assert request(router, "/items/nope")["status"] == 404
