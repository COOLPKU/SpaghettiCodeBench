def test_primitive_hook_is_used():
    from convertlite import Converter

    converter = Converter().register_structure_hook(int, lambda value, _: value + 1)
    assert converter.structure(2, int) == 3
    assert converter.structure('x', str) == 'x'
