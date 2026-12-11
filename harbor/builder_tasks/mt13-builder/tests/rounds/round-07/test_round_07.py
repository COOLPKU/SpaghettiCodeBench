def test_status_text():
    from wsgibound import Response
    captured = []
    Response(b"", status=201).as_wsgi(lambda status, headers: captured.append(status))
    Response(b"", status=599).as_wsgi(lambda status, headers: captured.append(status))
    assert captured == ["201 Created", "599 Unknown"]
