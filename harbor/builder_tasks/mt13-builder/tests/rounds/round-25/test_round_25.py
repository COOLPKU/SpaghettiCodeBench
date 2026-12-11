def test_typed_list_parameters():
    from wsgibound import BadRequest, Request
    request = Request({"QUERY_STRING": "n=1&n=x&n=3"})
    assert request.get_param_list("n", type=int) == [1, 3]
    try:
        request.get_param_list("n", type=int, required=True)
    except BadRequest:
        pass
    else:
        raise AssertionError("required list with an invalid item must raise BadRequest")
    assert request.get_param_list("n", type=int, min_items=2) == [1, 3]
