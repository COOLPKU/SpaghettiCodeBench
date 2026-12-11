def test_float_target_widens_integers():
    import pytest
    from convertlite import Converter, ConversionError

    assert Converter().structure(1.5, float) == 1.5
    assert Converter().structure(2, float) == 2.0
    with pytest.raises(ConversionError):
        Converter().structure('2.0', float)
