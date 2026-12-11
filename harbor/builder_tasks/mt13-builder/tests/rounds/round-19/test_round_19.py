def test_scalar_parameter_default():
    from wsgibound import Request
    request = Request({"QUERY_STRING": "a=1&a=2&b="})
    assert request.get_param("a") == "1"
    assert request.get_param("b") == ""
    assert request.get_param("c") is None
    assert request.get_param("c", "fallback") == "fallback"
