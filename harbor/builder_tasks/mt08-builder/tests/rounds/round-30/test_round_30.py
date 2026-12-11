def test_none_query_values_are_omitted(monkeypatch):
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
    HttpClient().get('http://example.test/q', params={'skip': None, 'keep': 'yes'})
    url = sent[0].full_url
    assert 'keep=yes' in url
    assert 'skip' not in url
