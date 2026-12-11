def test_list_target_from_list_input():
    import pytest
    from convertlite import Converter, ConversionError

    source = [1, 2]
    result = Converter().structure(source, list[int])
    assert result == [1, 2] and result is not source
    with pytest.raises(ConversionError):
        Converter().structure(['1'], list[int])
    assert Converter(strict=False).structure(['1', '2'], list[int]) == [1, 2]
