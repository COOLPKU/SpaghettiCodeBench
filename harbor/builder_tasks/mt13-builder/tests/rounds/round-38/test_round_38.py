def test_namespaced_bindings():
    from wsgibound import Request
    request = Request({"QUERY_STRING": "a=1&b=2"})
    request.bind_params({"a": {}}, namespace="first")
    request.bind_params({"b": {}}, namespace="second")
    assert request.params["first"] == {"a": "1"}
    assert request.params["second"] == {"b": "2"}
    try:
        request.bind_params({"a": {}}, namespace="first")
    except ValueError:
        pass
    else:
        raise AssertionError("reused namespace must raise ValueError")
    assert request.params["first"] == {"a": "1"}
    try:
        request.bind_params({"a": {}}, namespace="")
    except ValueError:
        pass
    else:
        raise AssertionError("empty namespace must raise ValueError")
