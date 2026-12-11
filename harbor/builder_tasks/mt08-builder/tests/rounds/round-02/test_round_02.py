def test_client_configuration_is_immutable(monkeypatch):
    from types import MappingProxyType
    from urlkit import ClientConfig
    source = {'X-Token': 'one'}
    config = ClientConfig(base_url='http://example.test', headers=source)
    source['X-Token'] = 'changed'
    assert config.base_url == 'http://example.test'
    assert config.headers['X-Token'] == 'one'
    assert isinstance(config.headers, MappingProxyType)
