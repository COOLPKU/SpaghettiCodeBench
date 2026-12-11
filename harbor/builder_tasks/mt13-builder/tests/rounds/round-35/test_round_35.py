def test_partial_schema():
    from wsgibound import BadRequest, Request
    request = Request({"QUERY_STRING": "q=1&bad=x"})
    schema = {"q": {"required": True}, "r": {"required": True}}
    assert request.get_params(schema, partial=True) == {"q": "1"}
    try:
        request.get_params(schema)
    except BadRequest:
        pass
    else:
        raise AssertionError("absent required field must raise BadRequest without partial")
    try:
        request.get_params({"bad": {"required": True, "type": int}}, partial=True)
    except BadRequest:
        pass
    else:
        raise AssertionError("present but invalid field must raise BadRequest with partial")
