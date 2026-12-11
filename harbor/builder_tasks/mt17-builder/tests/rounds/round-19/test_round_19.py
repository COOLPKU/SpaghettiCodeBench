def test_lists_nested_in_lists():
    import pytest
    from convertlite import Converter, ConversionError

    assert Converter(strict=False).structure([['1']], list[list[int]]) == [[1]]
    assert Converter().structure([[1]], list[list[int]]) == [[1]]
    with pytest.raises(ConversionError):
        Converter().structure([['1']], list[list[int]])
