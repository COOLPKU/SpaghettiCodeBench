def test_wsgi_emission():
    from wsgibound import Response
    captured = {}
    def start_response(status, headers):
        captured["status"] = status
        captured["headers"] = headers
    chunks = Response(b"hello").as_wsgi(start_response)
    assert chunks == [b"hello"]
    assert captured["status"] == "200 OK"
    assert ("Content-Length", "5") in captured["headers"]
    assert ("Content-Type", "text/plain; charset=utf-8") in captured["headers"]
