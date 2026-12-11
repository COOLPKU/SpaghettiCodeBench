def test_list_separator():
    from wsgibound import Request
    request = Request({"QUERY_STRING": "v=a,b&v=c,,d&empty="})
    assert request.get_param_list("v", separator=",") == ["a", "b", "c", "", "d"]
    assert request.get_param_list("empty", separator=",") == [""]
    try:
        request.get_param_list("v", separator="")
    except ValueError:
        pass
    else:
        raise AssertionError("empty separator must raise ValueError")
