def test_dictionary_key_error_path():
    import pytest
    from convertlite import Converter, ConversionError

    with pytest.raises(ConversionError) as caught:
        Converter(strict=False).structure({'bad': '1'}, dict[int, int])
    assert caught.value.path == ('bad',)
