def test_fixed_tuple_target():
    import pytest
    from convertlite import Converter, ConversionError

    assert Converter().structure([1, 'x'], tuple[int, str]) == (1, 'x')
    seen = []
    converter = Converter().register_structure_hook(int, lambda value, _: seen.append(value) or value)
    with pytest.raises(ConversionError):
        converter.structure([1], tuple[int, str])
    assert seen == []
