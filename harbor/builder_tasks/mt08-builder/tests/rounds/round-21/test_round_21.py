def test_explicit_timeout_is_forwarded(monkeypatch):
    import urlkit
    from urlkit import HttpClient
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
    HttpClient().get('http://example.test/', timeout=2.5)
    assert seen == [2.5]
