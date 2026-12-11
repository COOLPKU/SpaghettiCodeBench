from conftest import endpoint, request

def test_query_does_not_affect_path_match():
    from router import Router, Route
    seen=[]
    async def ep(scope,receive,send): seen.append((scope["path_params"],scope["query_string"])); await endpoint()(scope,receive,send)
    result=request(Router([Route("/users/{id}",ep)]),"/users/a",query_string=b"tab=info")
    assert result["status"] == 200 and seen == [({"id":"a"},b"tab=info")]
