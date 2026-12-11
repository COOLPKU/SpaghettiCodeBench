def test_response_text_honors_charset(monkeypatch):
    import urlkit
    from urlkit import HttpClient
    class Transport:
        status = 200
        headers = {'Content-Type': 'text/plain; charset=latin-1'}
        def read(self): return b'caf\xe9'
        def geturl(self): return 'http://example.test/'
        def __enter__(self): return self
        def __exit__(self, *exc): return None
    monkeypatch.setattr(urlkit, 'urlopen', lambda request, timeout=None: Transport())
    assert HttpClient().get('http://example.test/').text == 'café'
