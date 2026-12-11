def test_existing_query_is_preserved(monkeypatch):
    import urlkit
    from urlkit import HttpClient
    sent = []
    class Transport:
        status = 200
        headers = {}
        def read(self): return b''
        def geturl(self): return sent[0].full_url
        def __enter__(self): return self
        def __exit__(self, *exc): return None
    monkeypatch.setattr(urlkit, 'urlopen', lambda request, timeout=None: (sent.append(request) or Transport()))
    HttpClient().get('http://example.test/q?org=acme', params={'limit': 2})
    assert 'org=acme' in sent[0].full_url
    assert 'limit=2' in sent[0].full_url
