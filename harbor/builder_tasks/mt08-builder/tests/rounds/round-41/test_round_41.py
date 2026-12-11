def test_malformed_json_body_raises_client_error(monkeypatch):
    import pytest
    import urlkit
    from urlkit import ClientError, HttpClient
    class Transport:
        status = 200
        headers = {'Content-Type': 'application/json'}
        def read(self): return b'{nope'
        def geturl(self): return 'http://example.test/'
        def __enter__(self): return self
        def __exit__(self, *exc): return None
    monkeypatch.setattr(urlkit, 'urlopen', lambda request, timeout=None: Transport())
    response = HttpClient().get('http://example.test/')
    with pytest.raises(ClientError) as caught:
        response.json()
    assert caught.value.response is response
    assert response.text == '{nope'
