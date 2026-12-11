def test_lenient_scalar_policy():
    import pytest
    from convertlite import Converter, ConversionError

    lenient = Converter(strict=False)
    assert lenient.structure('2', int) == 2
    assert lenient.structure('2.5', float) == 2.5
    assert lenient.structure(0, bool) is False
    with pytest.raises(ConversionError):
        Converter().structure('2', int)
