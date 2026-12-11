def test_variable_tuple_target():
    import pytest
    from convertlite import Converter, ConversionError

    result = Converter().structure([1, 2], tuple[int, ...])
    assert result == (1, 2) and isinstance(result, tuple)
    with pytest.raises(ConversionError):
        Converter().structure(['1'], tuple[int, ...])
