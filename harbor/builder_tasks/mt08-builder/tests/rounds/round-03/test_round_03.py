def test_relative_path_joins_base_url(monkeypatch):
    import urlkit
    from urlkit import ClientConfig, HttpClient
    sent = []
    class Transport:
        status = 200
        headers = {}
        def read(self): return b''
        def geturl(self): return sent[0].full_url
        def __enter__(self): return self
        def __exit__(self, *exc): return None
    monkeypatch.setattr(urlkit, 'urlopen', lambda request, timeout=None: (sent.append(request) or Transport()))
    HttpClient(ClientConfig(base_url='http://example.test/api')).get('items')
    assert sent[0].full_url == 'http://example.test/api/items'
