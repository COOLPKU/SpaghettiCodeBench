def test_header_lookup_is_case_insensitive(monkeypatch):
    import urlkit
    from urlkit import HttpClient
    class Transport:
        status = 200
        headers = {'Content-Type': 'text/plain'}
        def read(self): return b'ok'
        def geturl(self): return 'http://example.test/'
        def __enter__(self): return self
        def __exit__(self, *exc): return None
    monkeypatch.setattr(urlkit, 'urlopen', lambda request, timeout=None: Transport())
    headers = HttpClient().get('http://example.test/').headers
    assert headers['Content-Type'] == 'text/plain'
    assert headers['content-type'] == 'text/plain'
    assert headers.get('CONTENT-TYPE') == 'text/plain'
