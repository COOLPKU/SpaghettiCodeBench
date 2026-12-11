def test_roundtrip_list_target():
    import pytest
    from convertlite import Converter, ConversionError

    assert Converter(strict=False).roundtrip(['1', '2'], list[int]) == [1, 2]
    assert Converter(strict=False).roundtrip(1, int) == 1
    with pytest.raises(ConversionError):
        Converter().roundtrip(['1'], list[int])
