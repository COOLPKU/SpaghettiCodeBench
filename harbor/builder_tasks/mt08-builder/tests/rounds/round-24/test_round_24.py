def test_json_body_is_encoded(monkeypatch):
    import json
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
    HttpClient().request('POST', 'http://example.test/', json_body={'n': 1})
    assert json.loads(sent[0].data) == {'n': 1}
