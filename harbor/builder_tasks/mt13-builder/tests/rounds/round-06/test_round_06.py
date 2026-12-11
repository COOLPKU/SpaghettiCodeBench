def test_repeated_response_headers():
    from wsgibound import Response
    response = Response(b"")
    response.add_header("Set-Cookie", "a=1")
    response.add_header("Set-Cookie", "b=2")
    assert response.headers.getlist("set-cookie") == ["a=1", "b=2"]
    captured = {}
    response.as_wsgi(lambda status, headers: captured.setdefault("headers", headers))
    cookies = [value for name, value in captured["headers"] if name.lower() == "set-cookie"]
    assert cookies == ["a=1", "b=2"]
