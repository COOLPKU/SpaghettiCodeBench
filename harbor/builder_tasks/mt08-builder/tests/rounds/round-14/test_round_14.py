def test_response_json(monkeypatch):
    import urlkit
    from urlkit import HttpClient
    class Transport:
        status = 200
        headers = {'Content-Type': 'application/json'}
        def read(self): return b'{"n": 2, "ok": true}'
        def geturl(self): return 'http://example.test/'
        def __enter__(self): return self
        def __exit__(self, *exc): return None
    monkeypatch.setattr(urlkit, 'urlopen', lambda request, timeout=None: Transport())
    assert HttpClient().get('http://example.test/').json() == {'n': 2, 'ok': True}
