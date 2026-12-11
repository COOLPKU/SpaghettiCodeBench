def test_response_text_is_utf8(monkeypatch):
    import urlkit
    from urlkit import HttpClient
    class Transport:
        status = 200
        headers = {}
        def read(self): return 'café'.encode('utf-8')
        def geturl(self): return 'http://example.test/'
        def __enter__(self): return self
        def __exit__(self, *exc): return None
    monkeypatch.setattr(urlkit, 'urlopen', lambda request, timeout=None: Transport())
    assert HttpClient().get('http://example.test/').text == 'café'
