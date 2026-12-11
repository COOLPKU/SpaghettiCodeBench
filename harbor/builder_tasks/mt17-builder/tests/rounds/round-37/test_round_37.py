def test_roundtrip_nested_mapping():
    import pytest
    from convertlite import Converter, ConversionError

    assert Converter(strict=False).roundtrip({'a': ['2']}, dict[str, list[int]]) == {'a': [2]}
    assert Converter(strict=False).roundtrip({'a': []}, dict[str, list[int]]) == {'a': []}
    with pytest.raises(ConversionError):
        Converter().roundtrip({'a': ['2']}, dict[str, list[int]])
