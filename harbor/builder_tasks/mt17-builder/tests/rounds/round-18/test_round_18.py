def test_list_index_error_path():
    import pytest
    from convertlite import Converter, ConversionError

    with pytest.raises(ConversionError) as caught:
        Converter(strict=False).structure(['1', 'bad', '3'], list[int])
    assert caught.value.path == (1,)
