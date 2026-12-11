def test_unstructure_mappings():
    from convertlite import Converter

    source = {'a': (1, 2)}
    assert Converter().unstructure(source) == {'a': [1, 2]}
    assert isinstance(source['a'], tuple)
    assert Converter().unstructure({'a': 1}) == {'a': 1}
