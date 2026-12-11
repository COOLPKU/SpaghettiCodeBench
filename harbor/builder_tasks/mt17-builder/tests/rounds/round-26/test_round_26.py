def test_sets_nested_in_lists():
    import pytest
    from convertlite import Converter, ConversionError

    result = Converter().structure([[1, 1]], list[set[int]])
    assert result == [{1}]
    assert all(isinstance(item, set) for item in result)
    with pytest.raises(ConversionError):
        Converter().structure([['1']], list[set[int]])
