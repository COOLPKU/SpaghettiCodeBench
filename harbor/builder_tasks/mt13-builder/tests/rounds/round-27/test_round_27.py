def test_alias_fallbacks():
    from wsgibound import Request
    request = Request({"QUERY_STRING": "primary=x&alt=5"})
    assert request.get_param("primary", aliases=("alt",)) == "x"
    assert request.get_param("secondary", "d", aliases=("alt",)) == "5"
    assert request.get_param("missing", "d", aliases=("other",)) == "d"
    assert request.get_param("primary", 9, type=int, aliases=("alt",)) == 9
