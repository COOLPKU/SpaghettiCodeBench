def test_redirect():
    from wsgibound import Response
    response = Response.redirect("/login")
    assert response.status == 302
    assert response.body == b""
    assert response.headers["location"] == "/login"
    captured = []
    response.as_wsgi(lambda status, headers: captured.append((status, headers)))
    assert captured[0][0] == "302 Found"
    assert ("Content-Length", "0") in captured[0][1]
    assert Response.redirect("/x", status=301).headers["location"] == "/x"
