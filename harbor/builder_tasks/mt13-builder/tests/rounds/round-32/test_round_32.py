def test_schema_extraction():
    import io
    from wsgibound import Request
    body = b"tag=a&tag=b"
    request = Request({
        "QUERY_STRING": "n=2&flag=yes",
        "CONTENT_TYPE": "application/x-www-form-urlencoded",
        "CONTENT_LENGTH": str(len(body)),
        "wsgi.input": io.BytesIO(body),
    })
    schema = {"n": {"type": int, "required": True}, "tag": {"source": "form", "many": True}, "missing": {"default": "d"}}
    result = request.get_params(schema)
    assert result == {"n": 2, "tag": ["a", "b"], "missing": "d"}
    assert schema["n"] == {"type": int, "required": True}
    try:
        request.get_params({"n": {"bogus": 1}})
    except ValueError:
        pass
    else:
        raise AssertionError("unknown schema option must raise ValueError")
