def test_body_length_limits():
    import io
    from wsgibound import BadRequest, Request
    def error_for(environ, **kwargs):
        environ["CONTENT_TYPE"] = "application/x-www-form-urlencoded"
        try:
            Request(environ, **kwargs).form
        except BadRequest as error:
            return error.status
        raise AssertionError("expected BadRequest")
    assert error_for({"CONTENT_LENGTH": "11", "wsgi.input": io.BytesIO(b"ab")}) == 400
    assert error_for({"CONTENT_LENGTH": "abc", "wsgi.input": io.BytesIO(b"")}) == 400
    assert error_for({"CONTENT_LENGTH": "99", "wsgi.input": io.BytesIO(b"ab")}, max_body=10) == 413
    exact = Request(
        {
            "CONTENT_TYPE": "application/x-www-form-urlencoded",
            "CONTENT_LENGTH": "2",
            "wsgi.input": io.BytesIO(b"a="),
        },
        max_body=2,
    )
    assert exact.form.items() == [("a", "")]
