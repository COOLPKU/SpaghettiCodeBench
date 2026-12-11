def test_cookie_parsing():
    from wsgibound import Request
    request = Request({"HTTP_COOKIE": "a=1; b=two=parts; broken; =x; spaced = 5 "})
    assert request.cookies.get("a") == "1"
    assert request.cookies.get("b") == "two=parts"
    assert "broken" not in request.cookies
    assert "" not in request.cookies
    assert request.cookies.get("spaced") == "5"
