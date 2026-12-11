def test_strict_integer_conversion():
    import pytest
    from convertlite import Converter, ConversionError

    converter = Converter()
    assert converter.strict is True
    assert converter.structure(3, int) == 3
    with pytest.raises(ConversionError):
        converter.structure('3', int)
