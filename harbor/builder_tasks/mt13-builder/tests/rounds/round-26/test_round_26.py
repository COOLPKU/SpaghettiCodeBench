def test_choices_after_conversion():
    from wsgibound import BadRequest, Request
    first = Request({"QUERY_STRING": "n=1&n=2&n=3"})
    chosen = Request({"QUERY_STRING": "n=3&n=1"})
    assert first.get_param("n", 9, type=int, choices=(2, 3)) == 9
    assert chosen.get_param("n", type=int, choices=(2, 3)) == 3
    try:
        first.get_param("n", type=int, choices=(2, 3), required=True)
    except BadRequest:
        pass
    else:
        raise AssertionError("required scalar outside choices must raise BadRequest")
    assert first.get_param_list("n", type=int, choices=(2, 3)) == [2, 3]
    assert first.get_param_list("n", choices=()) == []
    try:
        first.get_param_list("n", type=int, choices=(2, 3), required=True)
    except BadRequest:
        pass
    else:
        raise AssertionError("required list with a disallowed item must raise BadRequest")
