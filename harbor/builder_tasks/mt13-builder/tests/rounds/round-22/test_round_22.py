def test_parameter_conversion():
    from wsgibound import BadRequest, Request
    request = Request({"QUERY_STRING": "n=5&bad=x&empty="})
    assert request.get_param("n", type=int) == 5
    assert request.get_param("bad", 7, type=int) == 7
    assert request.get_param("empty", 7, type=int) == 7
    try:
        request.get_param("bad", type=int, required=True)
    except BadRequest:
        pass
    else:
        raise AssertionError("required conversion failure must raise BadRequest")
