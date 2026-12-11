def test_list_parameter_cardinality():
    from wsgibound import BadRequest, Request
    request = Request({"QUERY_STRING": "a=1&a=2&empty="})
    assert request.get_param_list("a") == ["1", "2"]
    assert request.get_param_list("missing", ["fallback"]) == ["fallback"]
    assert request.get_param_list("missing", min_items=2) is None
    for kwargs in ({"min_items": 3}, {"max_items": 1}):
        try:
            request.get_param_list("a", **kwargs)
        except BadRequest:
            pass
        else:
            raise AssertionError("cardinality violation must raise BadRequest")
    for kwargs in ({"min_items": -1}, {"max_items": True}, {"min_items": 3, "max_items": 2}):
        try:
            request.get_param_list("missing", **kwargs)
        except ValueError:
            pass
        else:
            raise AssertionError("invalid cardinality configuration must raise ValueError")
