def test_bind_parameters():
    from wsgibound import Request
    request = Request({"QUERY_STRING": "a=1&b=2"})
    first = request.bind_params({"a": {}})
    assert first == {"a": "1"}
    assert request.params == {"a": "1"}
    second = request.bind_params({"b": {}})
    assert second == {"b": "2"}
    assert request.params == {"b": "2"}
