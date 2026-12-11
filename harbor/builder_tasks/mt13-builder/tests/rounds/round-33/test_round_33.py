def test_list_uniqueness():
    from wsgibound import Request
    request = Request({"QUERY_STRING": "v=1&v=1&v=2&v=3&v=2"})
    assert request.get_param_list("v", type=int, unique=True) == [1, 2, 3]
    assert request.get_param_list("v", type=int) == [1, 1, 2, 3, 2]
