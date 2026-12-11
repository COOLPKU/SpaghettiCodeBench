def test_json_response():
    from wsgibound import Response
    response = Response.json({"a": 1, "b": [2, 3]})
    assert response.body == b'{"a":1,"b":[2,3]}'
    assert response.status == 200
    captured = {}
    response.as_wsgi(lambda status, headers: captured.setdefault("headers", headers))
    assert ("Content-Type", "application/json") in captured["headers"]
