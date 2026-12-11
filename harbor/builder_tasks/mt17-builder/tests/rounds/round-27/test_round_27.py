def test_fixed_tuples_nested_in_lists():
    import pytest
    from convertlite import Converter, ConversionError

    assert Converter().structure([[1, 'x']], list[tuple[int, str]]) == [(1, 'x')]
    with pytest.raises(ConversionError) as caught:
        Converter().structure([[1]], list[tuple[int, str]])
    assert caught.value.path == (0,)
