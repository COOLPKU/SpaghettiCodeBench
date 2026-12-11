def test_json_body():
    import io
    from wsgibound import BadRequest, Request
    def request(data, content_type="application/json"):
        return Request({
            "CONTENT_TYPE": content_type,
            "CONTENT_LENGTH": str(len(data)),
            "wsgi.input": io.BytesIO(data),
        })
    assert request(b'{"a": 1}').json() == {"a": 1}
    for bad in (b"{", b""):
        try:
            request(bad).json()
        except BadRequest:
            pass
        else:
            raise AssertionError("invalid JSON must raise BadRequest")
    try:
        request(b"{}", content_type="text/plain").json()
    except BadRequest:
        pass
    else:
        raise AssertionError("wrong content type must raise BadRequest")
