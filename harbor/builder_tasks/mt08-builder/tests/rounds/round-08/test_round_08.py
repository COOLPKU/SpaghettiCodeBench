def test_per_request_header_overrides_default(monkeypatch):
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
    client = HttpClient(ClientConfig(headers={'X-Mode': 'default'}))
    client.get('http://example.test/', headers={'X-Mode': 'local'})
    assert sent[0].get_header('X-Mode') == 'local'
