from conftest import endpoint, request

def test_string_parameter_is_captured_without_mutating_input_scope():
    from router import Router, Route
    original={"type":"http","method":"GET","path":"/users/a7","query_string":b"","headers":[]}
    seen=[]
    async def ep(scope,receive,send):
        seen.append(scope["path_params"]); await endpoint()(scope,receive,send)
    result=request(Router([Route("/users/{user_id}",ep)]),"/users/a7",asgi_scope=original)
    assert result["status"] == 200 and seen == [{"user_id":"a7"}]
    assert "path_params" not in original
