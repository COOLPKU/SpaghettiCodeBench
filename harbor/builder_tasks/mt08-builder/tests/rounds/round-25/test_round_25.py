def test_json_body_sets_content_type(monkeypatch):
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
    HttpClient().request('POST', 'http://example.test/', json_body={})
    assert sent[0].get_header('Content-Type') == 'application/json'
