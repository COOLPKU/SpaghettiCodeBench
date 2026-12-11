def test_string_target_is_strict():
    import pytest
    from convertlite import Converter, ConversionError

    assert Converter().structure('ok', str) == 'ok'
    for value in (2, 1.5, True, [1]):
        with pytest.raises(ConversionError):
            Converter().structure(value, str)
