def test_hook_failure_is_wrapped():
    import pytest
    from convertlite import Converter, ConversionError

    converter = Converter().register_structure_hook(int, lambda value, _: 1 / 0)
    with pytest.raises(ConversionError) as caught:
        converter.structure(1, int)
    assert isinstance(caught.value.__cause__, ZeroDivisionError)
    assert Converter().register_structure_hook(int, lambda value, _: value).structure(4, int) == 4
