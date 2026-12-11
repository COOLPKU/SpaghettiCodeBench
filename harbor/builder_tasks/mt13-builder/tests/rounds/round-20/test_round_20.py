def test_required_parameter():
    from wsgibound import BadRequest, Request
    request = Request({"QUERY_STRING": "a="})
    assert request.get_param("a", required=True) == ""
    try:
        request.get_param("missing", required=True)
    except BadRequest:
        pass
    else:
        raise AssertionError("missing required parameter must raise BadRequest")
