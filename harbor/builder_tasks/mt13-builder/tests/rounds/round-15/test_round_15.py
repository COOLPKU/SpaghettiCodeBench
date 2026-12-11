def test_form_body_parsing():
    import io
    from wsgibound import BadRequest, Request
    body = b"a=1&a=2&b=x+y"
    environ = {
        "REQUEST_METHOD": "POST",
        "CONTENT_TYPE": "application/x-www-form-urlencoded; charset=UTF-8",
        "CONTENT_LENGTH": str(len(body)),
        "wsgi.input": io.BytesIO(body),
    }
    request = Request(environ)
    assert request.form.getlist("a") == ["1", "2"]
    assert request.form.get("b") == "x y"
    assert Request({"CONTENT_TYPE": "text/plain"}).form.items() == []
    try:
        Request({
            "CONTENT_TYPE": "application/x-www-form-urlencoded",
            "CONTENT_LENGTH": "5",
            "wsgi.input": io.BytesIO(b"ab"),
        }).form
    except BadRequest:
        pass
    else:
        raise AssertionError("short body must raise BadRequest")
