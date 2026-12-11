def test_non_numeric_timeout_is_rejected():
    import pytest
    from urlkit import ClientConfig
    with pytest.raises(TypeError):
        ClientConfig(timeout='slow')
    assert ClientConfig(timeout=None).timeout is None
