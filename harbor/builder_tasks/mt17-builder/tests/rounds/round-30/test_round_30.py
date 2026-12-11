def test_hooks_apply_inside_mappings():
    from convertlite import Converter

    converter = Converter().register_structure_hook(int, lambda value, _: value + 5)
    assert converter.structure({'a': 1}, dict[str, int]) == {'a': 6}
    assert converter.structure({1: 1}, dict[int, int]) == {6: 6}
