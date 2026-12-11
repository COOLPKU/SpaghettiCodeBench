from conftest import endpoint

def test_per_call_path_default():
    from router import Router, Route
    router=Router([Route("/users",endpoint(),name="users")])
    assert router.url_for("users",path_default="/api") == "/api/users"
    assert router.url_for("users",path_default="/api",path_prefix="/v2") == "/v2/users"
    assert router.url_for("users") == "/users"
