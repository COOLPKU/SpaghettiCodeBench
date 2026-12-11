def test_non_mapping_headers_are_rejected(monkeypatch):
    import pytest
    import urlkit
    from urlkit import HttpClient
    monkeypatch.setattr(urlkit, 'urlopen', lambda request, timeout=None: None)
    with pytest.raises(TypeError):
        HttpClient().get('http://example.test/', headers='X-Token')
