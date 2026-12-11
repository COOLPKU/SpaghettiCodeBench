def test_request_method_and_path():
    from wsgibound import Request
    default = Request({})
    assert default.method == "GET"
    assert default.path == "/"
    request = Request({"REQUEST_METHOD": "post", "PATH_INFO": "/items"})
    assert request.method == "POST"
    assert request.path == "/items"
    assert Request({"PATH_INFO": ""}).path == "/"
