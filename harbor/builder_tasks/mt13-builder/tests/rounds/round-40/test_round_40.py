def test_router_dispatch():
    from wsgibound import Response, Router
    router = Router()
    router.add("/hello", lambda request: Response("hi " + request.method))
    captured = {}
    def start_response(status, headers):
        captured["status"] = status
    body = router.dispatch({"PATH_INFO": "/hello", "REQUEST_METHOD": "GET"}, start_response)
    assert body == [b"hi GET"]
    assert captured["status"] == "200 OK"
    assert router.dispatch({"PATH_INFO": "/missing"}, lambda status, headers: None) == [b"Not Found"]
    router.add("/hello", lambda request: Response("posted"), methods=("POST",))
    seen = []
    body = router.dispatch(
        {"PATH_INFO": "/hello", "REQUEST_METHOD": "DELETE"},
        lambda status, headers: seen.append((status, dict(headers))),
    )
    assert body == [b"Method Not Allowed"]
    assert seen[0][0].startswith("405 ")
    assert seen[0][1]["Allow"] == "GET, POST"
    try:
        router.add("relative", lambda request: Response("x"))
    except ValueError:
        pass
    else:
        raise AssertionError("route paths must start with a slash")
