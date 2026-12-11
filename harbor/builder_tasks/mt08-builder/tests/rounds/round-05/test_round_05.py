def test_reserved_query_characters_are_encoded(monkeypatch):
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
    HttpClient().get('http://example.test/q', params={'range': 'a b&c'})
    url = sent[0].full_url
    assert 'range=a+b%26c' in url
    assert 'a b&c' not in url
