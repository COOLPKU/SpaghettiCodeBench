def test_basic_get_request(monkeypatch):
    import urlkit
    from urlkit import HttpClient
    sent = []
    class Transport:
        status = 204
        headers = {}
        def read(self): return b''
        def geturl(self): return sent[0].full_url
        def __enter__(self): return self
        def __exit__(self, *exc): return None
    def fake(request, timeout=None):
        sent.append(request)
        return Transport()
    monkeypatch.setattr(urlkit, 'urlopen', fake)
    response = HttpClient().get('http://example.test/health')
    assert isinstance(response, urlkit.Response)
    assert sent[0].get_method() == 'GET'
    assert sent[0].full_url == 'http://example.test/health'
