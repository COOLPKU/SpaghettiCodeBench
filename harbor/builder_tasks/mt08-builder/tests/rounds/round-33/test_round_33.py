def test_transport_url_error_becomes_client_error(monkeypatch):
    import pytest
    from urllib.error import URLError
    import urlkit
    from urlkit import ClientError, HttpClient
    def fake(request, timeout=None):
        raise URLError('connection refused')
    monkeypatch.setattr(urlkit, 'urlopen', fake)
    with pytest.raises(ClientError) as caught:
        HttpClient().get('http://example.test/')
    assert 'connection refused' in str(caught.value)
