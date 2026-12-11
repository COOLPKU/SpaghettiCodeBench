def test_buffered_response_reports_closed(monkeypatch):
    import urlkit
    from urlkit import HttpClient
    class Transport:
        status = 200
        headers = {}
        closed = False
        def read(self): return b''
        def geturl(self): return 'http://example.test/'
        def __enter__(self): return self
        def __exit__(self, *exc):
            self.closed = True
            return None
    transport = Transport()
    monkeypatch.setattr(urlkit, 'urlopen', lambda request, timeout=None: transport)
    response = HttpClient().get('http://example.test/')
    assert transport.closed is True
    assert response.closed is True
