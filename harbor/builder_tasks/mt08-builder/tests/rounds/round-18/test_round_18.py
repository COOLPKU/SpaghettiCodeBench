def test_empty_method_is_rejected(monkeypatch):
    import pytest
    import urlkit
    from urlkit import HttpClient
    monkeypatch.setattr(urlkit, 'urlopen', lambda request, timeout=None: None)
    with pytest.raises(ValueError):
        HttpClient().request('   ', 'http://example.test/')
