def test_default_accept_header(monkeypatch):
    import urlkit
    from urlkit import HttpClient
    sent = []
    class Transport:
        status = 200
        headers = {}
        def read(self): return b''
        def geturl(self): return 'http://example.test/'
        def __enter__(self): return self
        def __exit__(self, *exc): return None
    monkeypatch.setattr(urlkit, 'urlopen', lambda request, timeout=None: (sent.append(request) or Transport()))
    HttpClient().get('http://example.test/')
    assert sent[0].get_header('Accept') == 'application/json'
