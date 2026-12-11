def test_bounds_and_validate():
    from wsgibound import BadRequest, Request
    request = Request({"QUERY_STRING": "n=5&low=0&bad=-1"})
    assert request.get_param("n", type=int, minimum=1, maximum=10) == 5
    assert request.get_param("low", 3, type=int, minimum=1) == 3
    try:
        request.get_param("low", type=int, minimum=1, required=True)
    except BadRequest:
        pass
    else:
        raise AssertionError("required out-of-bounds value must raise BadRequest")
    try:
        request.get_param("absent", type=int, minimum=5, maximum=1)
    except ValueError:
        pass
    else:
        raise AssertionError("reversed bounds must raise ValueError before reading data")
    assert request.get_param("n", type=int, validate=lambda value: value > 10) is None
    try:
        request.get_param("n", type=int, validate=lambda value: value > 10, required=True)
    except BadRequest:
        pass
    else:
        raise AssertionError("required validator rejection must raise BadRequest")
    def reject(value):
        raise ValueError("no")
    assert request.get_param("n", 3, type=int, validate=reject) == 3
    try:
        request.get_param("absent", validate="not-callable")
    except ValueError:
        pass
    else:
        raise AssertionError("non-callable validate must raise ValueError")
