def test_query_decoding():
    from wsgibound import Request
    request = Request({"QUERY_STRING": "q=%C3%A9+ok&bad=%ZZ&name=a%3Db"})
    assert request.query.get("q") == "\u00e9 ok"
    assert request.query.get("bad") == "%ZZ"
    assert request.query.get("name") == "a=b"
