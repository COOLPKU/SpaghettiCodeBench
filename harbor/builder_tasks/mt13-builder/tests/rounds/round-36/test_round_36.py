def test_unknown_parameters():
    from wsgibound import BadRequest, Request
    request = Request({"QUERY_STRING": "known=1&extra=2&alias=3"})
    assert request.get_params({"known": {}}, unknown="ignore") == {"known": "1"}
    try:
        request.get_params({"known": {}}, unknown="raise")
    except BadRequest:
        pass
    else:
        raise AssertionError("undeclared query keys must raise BadRequest")
    clean = Request({"QUERY_STRING": "known=1&alias=3"})
    assert clean.get_params({"known": {}, "alias": {}}, unknown="raise") == {"known": "1", "alias": "3"}
    try:
        request.get_params({"known": {}}, unknown="bogus")
    except ValueError:
        pass
    else:
        raise AssertionError("invalid unknown policy must raise ValueError")
