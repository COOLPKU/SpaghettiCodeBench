def test_sequence_targets_accept_iterators():
    import pytest
    from convertlite import Converter, ConversionError

    assert Converter().structure(iter([1, 2]), list[int]) == [1, 2]
    assert Converter().structure(iter([1, 2]), tuple[int, ...]) == (1, 2)
    with pytest.raises(ConversionError):
        Converter().structure(3, list[int])
    with pytest.raises(ConversionError):
        Converter().structure({'a': 1}, list[int])
