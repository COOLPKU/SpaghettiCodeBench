def test_case_insensitive_headers():
    from wsgibound import Response
    response = Response(b"", headers=[("X-Test", "one")])
    assert response.headers["x-test"] == "one"
    assert response.headers.get("missing", "fallback") == "fallback"
    response.set_header("X-Test", "two")
    assert response.headers.getlist("X-Test") == ["two"]
    try:
        response.headers["absent"]
    except KeyError:
        pass
    else:
        raise AssertionError("missing header must raise KeyError")
