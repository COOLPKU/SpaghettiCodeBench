def test_dictionary_value_error_path():
    import pytest
    from convertlite import Converter, ConversionError

    with pytest.raises(ConversionError) as caught:
        Converter(strict=False).structure({'1': 'bad'}, dict[int, int])
    assert caught.value.path == (1,)
