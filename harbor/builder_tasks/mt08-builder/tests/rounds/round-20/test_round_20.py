def test_http_error_retains_response_body(monkeypatch):
    import io
    import pytest
    from urllib.error import HTTPError
    import urlkit
    from urlkit import ClientError, HttpClient
    headers = {'Content-Type': 'text/plain'}
    def fake(request, timeout=None):
        raise HTTPError(request.full_url, 422, 'invalid', headers, io.BytesIO(b'bad payload'))
    monkeypatch.setattr(urlkit, 'urlopen', fake)
    with pytest.raises(ClientError) as caught:
        HttpClient().get('http://example.test/none')
    assert caught.value.response.content == b'bad payload'
    assert caught.value.response.text == 'bad payload'
