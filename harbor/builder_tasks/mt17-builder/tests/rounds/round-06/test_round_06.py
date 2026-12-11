def test_lossless_integer_guarantee():
    import pytest
    from convertlite import Converter, ConversionError

    assert Converter(strict=False).structure(2.0, int) == 2
    with pytest.raises(ConversionError):
        Converter(strict=False).structure(2.5, int)
    with pytest.raises(ConversionError):
        Converter().structure(2.0, int)
