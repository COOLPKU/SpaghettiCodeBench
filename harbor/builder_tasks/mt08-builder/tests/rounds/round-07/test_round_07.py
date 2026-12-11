def test_default_client_headers_are_sent(monkeypatch):
    import urlkit
    from urlkit import ClientConfig, HttpClient
    sent = []
    class Transport:
        status = 200
        headers = {}
        def read(self): return b''
        def geturl(self): return 'http://example.test/'
        def __enter__(self): return self
        def __exit__(self, *exc): return None
    monkeypatch.setattr(urlkit, 'urlopen', lambda request, timeout=None: (sent.append(request) or Transport()))
    HttpClient(ClientConfig(headers={'X-Token': 'abc'})).get('http://example.test/')
    assert sent[0].get_header('X-Token') == 'abc'
