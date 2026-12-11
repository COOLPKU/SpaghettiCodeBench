def test_bool_target_rejects_integers():
    import pytest
    from convertlite import Converter, ConversionError

    assert Converter().structure(True, bool) is True
    with pytest.raises(ConversionError):
        Converter().structure(1, bool)
