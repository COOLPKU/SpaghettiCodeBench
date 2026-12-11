def test_lists_nested_in_dictionaries():
    import pytest
    from convertlite import Converter, ConversionError

    assert Converter(strict=False).structure({'a': ['1']}, dict[str, list[int]]) == {'a': [1]}
    assert Converter().structure({'a': [1]}, dict[str, list[int]]) == {'a': [1]}
    with pytest.raises(ConversionError):
        Converter().structure({'a': ['1']}, dict[str, list[int]])
