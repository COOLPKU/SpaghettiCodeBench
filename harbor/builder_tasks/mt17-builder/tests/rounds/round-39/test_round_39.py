def test_unsupported_target_message():
    import pytest
    from convertlite import Converter, ConversionError

    with pytest.raises(ConversionError) as caught:
        Converter().structure(1, bytes)
    assert 'bytes' in str(caught.value)
    assert caught.value.path == ()
