def test_query_multivalues():
    from wsgibound import Request
    request = Request({"QUERY_STRING": "a=1&a=2&b="})
    assert request.query.get("a") == "1"
    assert request.query.getlist("a") == ["1", "2"]
    assert request.query.get("b") == ""
    assert request.query.get("c", "d") == "d"
    assert request.query.items() == [("a", "1"), ("a", "2"), ("b", "")]
