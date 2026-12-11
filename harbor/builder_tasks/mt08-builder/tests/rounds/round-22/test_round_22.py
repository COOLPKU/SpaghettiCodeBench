def test_configured_timeout_is_used(monkeypatch):
    import urlkit
    from urlkit import ClientConfig, HttpClient
    seen = []
    class Transport:
        status = 200
        headers = {}
        def read(self): return b''
        def geturl(self): return 'http://example.test/'
        def __enter__(self): return self
        def __exit__(self, *exc): return None
    def fake(request, timeout=None):
        seen.append(timeout)
        return Transport()
    monkeypatch.setattr(urlkit, 'urlopen', fake)
    HttpClient(ClientConfig(timeout=4)).get('http://example.test/')
    assert seen == [4]
