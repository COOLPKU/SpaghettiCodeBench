def test_header_parameter_source():
    from wsgibound import Request
    request = Request({"HTTP_X_COUNT": "7", "HTTP_ACCEPT": "text/html, application/json"})
    assert request.get_param("X-Count", source="header") == "7"
    assert request.get_param_list("Accept", source="header") == ["text/html", "application/json"]
    assert request.get_param("Missing", "d", source="header") == "d"
