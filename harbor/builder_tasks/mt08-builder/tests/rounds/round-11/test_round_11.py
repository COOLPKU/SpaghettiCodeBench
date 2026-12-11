def test_response_content_is_bytes(monkeypatch):
    import urlkit
    from urlkit import HttpClient
    class Transport:
        status = 200
        headers = {}
        def read(self): return bytearray(b'payload')
        def geturl(self): return 'http://example.test/'
        def __enter__(self): return self
        def __exit__(self, *exc): return None
    monkeypatch.setattr(urlkit, 'urlopen', lambda request, timeout=None: Transport())
    content = HttpClient().get('http://example.test/').content
    assert content == b'payload'
    assert isinstance(content, bytes)
