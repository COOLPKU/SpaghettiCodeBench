def test_set_target():
    import pytest
    from convertlite import Converter, ConversionError

    result = Converter().structure([1, 1], set[int])
    assert result == {1} and isinstance(result, set)
    with pytest.raises(ConversionError):
        Converter().structure([1, 'x'], set[int])
