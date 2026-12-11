def test_dictionaries_nested_in_dictionaries():
    import pytest
    from convertlite import Converter, ConversionError

    assert Converter(strict=False).structure({'a': {'1': '2'}}, dict[str, dict[int, int]]) == {'a': {1: 2}}
    with pytest.raises(ConversionError) as caught:
        Converter(strict=False).structure({'a': {'bad': '2'}}, dict[str, dict[int, int]])
    assert caught.value.path == ('a', 'bad')
