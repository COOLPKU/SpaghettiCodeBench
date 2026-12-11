def test_string_body_utf8():
    from wsgibound import Response
    response = Response("h\u00e9llo")
    assert response.body == b"h\xc3\xa9llo"
    captured = {}
    response.as_wsgi(lambda status, headers: captured.update(status=status, headers=headers))
    assert ("Content-Length", "6") in captured["headers"]
