def test_cookie_parameter_source():
    from wsgibound import Request
    request = Request({"HTTP_COOKIE": "Token=abc; token=xyz; n=1"})
    assert request.get_param("Token", source="cookie") == "abc"
    assert request.get_param("token", source="cookie") == "xyz"
    assert request.get_param("TOKEN", source="cookie") is None
    assert request.get_param("token", source="cookie", casefold=True) == "abc"
    assert request.get_param_list("token", source="cookie", casefold=True) == ["abc", "xyz"]
