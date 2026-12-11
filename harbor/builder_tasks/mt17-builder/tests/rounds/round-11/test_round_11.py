def test_list_target_accepts_tuples():
    import pytest
    from convertlite import Converter, ConversionError

    assert Converter().structure((1, 2), list[int]) == [1, 2]
    assert Converter().structure((), list[int]) == []
    with pytest.raises(ConversionError):
        Converter().structure(3, list[int])
