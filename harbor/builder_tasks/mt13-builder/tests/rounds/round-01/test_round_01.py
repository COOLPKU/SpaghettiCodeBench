def test_bytes_response():
    from wsgibound import Response
    response = Response(b"hello")
    assert response.body == b"hello"
    assert response.status == 200
    assert Response(b"x", status=201).status == 201
