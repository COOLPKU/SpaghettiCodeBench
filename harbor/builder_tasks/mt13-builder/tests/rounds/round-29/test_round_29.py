def test_json_parameter_source():
    import io
    from wsgibound import BadRequest, Request
    body = b'{"count": 3, "tags": ["a", "b"], "name": "n"}'
    request = Request({
        "CONTENT_TYPE": "application/json",
        "CONTENT_LENGTH": str(len(body)),
        "wsgi.input": io.BytesIO(body),
    })
    assert request.get_param("count", source="json") == 3
    assert request.get_param_list("tags", source="json") == ["a", "b"]
    assert request.get_param_list("name", source="json") == ["n"]
    assert request.get_param("missing", 0, source="json") == 0
    bad = Request({"CONTENT_TYPE": "application/json", "CONTENT_LENGTH": "2", "wsgi.input": io.BytesIO(b"[]")})
    try:
        bad.get_param("count", source="json")
    except BadRequest:
        pass
    else:
        raise AssertionError("non-object JSON must raise BadRequest")
