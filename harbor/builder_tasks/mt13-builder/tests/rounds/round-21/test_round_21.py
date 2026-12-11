def test_source_precedence():
    import io
    from wsgibound import Request
    body = b"a=form&b=2"
    environ = {
        "QUERY_STRING": "a=query",
        "CONTENT_TYPE": "application/x-www-form-urlencoded",
        "CONTENT_LENGTH": str(len(body)),
        "wsgi.input": io.BytesIO(body),
    }
    request = Request(environ)
    assert request.get_param("a", source=("query", "form")) == "query"
    assert request.get_param("a", source=("form", "query")) == "form"
    assert request.get_param("b", source=("query", "form")) == "2"
    try:
        request.get_param("a", source=("query", "bogus"))
    except ValueError:
        pass
    else:
        raise AssertionError("unknown source names must raise ValueError")
    try:
        request.get_param("a", source=())
    except ValueError:
        pass
    else:
        raise AssertionError("empty source sequences must raise ValueError")
