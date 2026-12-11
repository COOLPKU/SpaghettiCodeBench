def test_response_status(monkeypatch):
    import urlkit
    from urlkit import HttpClient
    class Transport:
        status = 201
        headers = {}
        def read(self): return b''
        def geturl(self): return 'http://example.test/'
        def __enter__(self): return self
        def __exit__(self, *exc): return None
    monkeypatch.setattr(urlkit, 'urlopen', lambda request, timeout=None: Transport())
    assert HttpClient().get('http://example.test/').status_code == 201
