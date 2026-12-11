def test_hook_failure_reports_path():
    import pytest
    from convertlite import Converter, ConversionError

    converter = Converter().register_structure_hook(int, lambda value, _: 1 / 0)
    with pytest.raises(ConversionError) as caught:
        converter.structure(1, int, path=('row', 2))
    assert caught.value.path == ('row', 2)
    assert str(caught.value).endswith(" @ $['row'][2]")
