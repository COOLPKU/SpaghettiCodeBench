def test_case_insensitive_names():
    from wsgibound import Request
    request = Request({"QUERY_STRING": "Name=x&other=1"})
    assert request.get_param("name", casefold=True) == "x"
    assert request.get_param("name") is None
    assert request.get_param_list("NAME", casefold=True) == ["x"]
