def test_parameter_normalization():
    from wsgibound import BadRequest, Request
    request = Request({"QUERY_STRING": "n=%205%20&bad=x"})
    assert request.get_param("n", type=int, normalize=str.strip) == 5
    assert request.get_param("bad", 3, type=int, normalize=int) == 3
    try:
        request.get_param("absent", normalize="not-callable")
    except ValueError:
        pass
    else:
        raise AssertionError("non-callable normalize must raise ValueError")
    try:
        request.get_param("bad", type=int, normalize=str.strip, required=True)
    except BadRequest:
        pass
    else:
        raise AssertionError("normalized required failure must raise BadRequest")
