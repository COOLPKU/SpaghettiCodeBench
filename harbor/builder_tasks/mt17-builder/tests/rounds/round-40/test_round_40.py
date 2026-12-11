def test_lenient_mode_rejects_bool_for_int():
    import pytest
    from convertlite import Converter, ConversionError

    with pytest.raises(ConversionError):
        Converter(strict=False).structure(True, int)
    assert Converter(strict=False).structure('2', int) == 2
    with pytest.raises(ConversionError):
        Converter().structure(True, int)
