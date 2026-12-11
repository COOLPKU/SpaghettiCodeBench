def test_head_request_has_no_body(monkeypatch):
    import pytest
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
    HttpClient().request('HEAD', 'http://example.test/')
    assert sent[0].get_method() == 'HEAD'
    assert sent[0].data is None
    with pytest.raises(ValueError):
        HttpClient().request('HEAD', 'http://example.test/', data=b'body')
