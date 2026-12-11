def test_unstructure_sequences():
    from convertlite import Converter

    converter = Converter()
    assert converter.unstructure((1, (2,))) == [1, [2]]
    assert converter.unstructure({1}) == [1]
    assert converter.unstructure(3) == 3
