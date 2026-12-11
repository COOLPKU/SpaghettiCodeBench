def test_unhashable_set_elements():
    import pytest
    from convertlite import Converter, ConversionError

    with pytest.raises(ConversionError) as caught:
        Converter().structure([[1]], set[list[int]])
    assert 'unhashable' in str(caught.value)
