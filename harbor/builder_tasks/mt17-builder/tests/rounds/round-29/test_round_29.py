def test_hooks_apply_at_nested_depth():
    from convertlite import Converter

    converter = Converter().register_structure_hook(int, lambda value, _: value + 5)
    assert converter.structure([[1]], list[list[int]]) == [[6]]
    assert converter.structure(['a'], list[str]) == ['a']
