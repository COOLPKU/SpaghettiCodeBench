def test_request_headers():
    from wsgibound import Request
    request = Request({
        "HTTP_X_TRACE": "abc",
        "HTTP_ACCEPT": "text/html, application/json",
        "CONTENT_TYPE": "text/plain",
    })
    assert request.headers["X-Trace"] == "abc"
    assert request.headers.get("x-trace") == "abc"
    assert request.headers.getlist("accept") == ["text/html", "application/json"]
    assert request.headers.get("content-type") == "text/plain"
