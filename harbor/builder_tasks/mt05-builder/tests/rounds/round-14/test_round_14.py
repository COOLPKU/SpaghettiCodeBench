from conftest import endpoint, request

def test_redirect_can_be_disabled():
    from router import Router, Route
    router=Router([Route("/docs",endpoint())],redirect_slashes=False)
    assert request(router,"/docs/")["status"] == 404 and request(router,"/docs")["status"] == 200
