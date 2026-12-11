def test_unstructure_iterators():
    from convertlite import Converter

    assert Converter().unstructure(iter([1, 2])) == [1, 2]
    assert Converter().unstructure(iter([(1, 2)])) == [[1, 2]]
