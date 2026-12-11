def test_http_error_becomes_client_error(monkeypatch):
    import io
    import pytest
    from urllib.error import HTTPError
    import urlkit
    from urlkit import ClientError, HttpClient
    def fake(request, timeout=None):
        raise HTTPError(request.full_url, 404, 'not found', {}, io.BytesIO(b'missing'))
    monkeypatch.setattr(urlkit, 'urlopen', fake)
    with pytest.raises(ClientError) as caught:
        HttpClient().get('http://example.test/none')
    assert caught.value.response.status_code == 404
