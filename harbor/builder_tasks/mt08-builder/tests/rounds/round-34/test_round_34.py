def test_transport_error_is_chained(monkeypatch):
    import pytest
    from urllib.error import URLError
    import urlkit
    from urlkit import ClientError, HttpClient
    original = URLError('offline')
    def fake(request, timeout=None):
        raise original
    monkeypatch.setattr(urlkit, 'urlopen', fake)
    with pytest.raises(ClientError) as caught:
        HttpClient().get('http://example.test/')
    assert caught.value.__cause__ is original
