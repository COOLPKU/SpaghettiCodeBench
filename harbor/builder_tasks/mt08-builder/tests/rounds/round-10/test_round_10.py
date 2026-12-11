def test_response_headers_are_read_only(monkeypatch):
    import pytest
    import urlkit
    from urlkit import HttpClient
    class Transport:
        status = 200
        headers = {'X-Request-Id': 'r1'}
        def read(self): return b''
        def geturl(self): return 'http://example.test/'
        def __enter__(self): return self
        def __exit__(self, *exc): return None
    monkeypatch.setattr(urlkit, 'urlopen', lambda request, timeout=None: Transport())
    headers = HttpClient().get('http://example.test/').headers
    assert headers['X-Request-Id'] == 'r1'
    with pytest.raises(TypeError):
        headers['X-Request-Id'] = 'other'
