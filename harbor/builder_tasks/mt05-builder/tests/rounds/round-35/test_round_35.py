from conftest import endpoint

def test_request_path_parameters_are_per_call_defaults():
    from router import Router, Route
    router=Router([Route("/users/{user_id}",endpoint(),name="user")])
    scope={"path_params":{"user_id":"a7","unused":"x"}}
    assert router.url_for("user",request_scope=scope) == "/users/a7"
    assert router.url_for("user",request_scope=scope,user_id="b8") == "/users/b8"
