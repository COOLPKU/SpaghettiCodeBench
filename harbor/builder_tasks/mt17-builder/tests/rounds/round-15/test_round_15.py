def test_dictionary_target():
    import pytest
    from convertlite import Converter, ConversionError

    source = {'1': '2'}
    assert Converter(strict=False).structure(source, dict[int, int]) == {1: 2}
    assert source == {'1': '2'}
    with pytest.raises(ConversionError):
        Converter().structure({'1': 2}, dict[int, int])
