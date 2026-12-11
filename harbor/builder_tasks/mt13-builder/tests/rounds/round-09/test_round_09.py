def test_unsupported_body_types():
    from wsgibound import Response
    assert Response(None).body == b""
    for value in (42, ["a"], {"a": 1}):
        try:
            Response(value)
        except TypeError as error:
            assert "unsupported response body type" in str(error)
        else:
            raise AssertionError("unsupported body must raise TypeError")
