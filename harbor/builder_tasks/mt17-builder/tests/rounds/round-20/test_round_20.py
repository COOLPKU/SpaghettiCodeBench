def test_dictionaries_nested_in_lists():
    import pytest
    from convertlite import Converter, ConversionError

    assert Converter(strict=False).structure([{'1': '2'}], list[dict[int, int]]) == [{1: 2}]
    with pytest.raises(ConversionError):
        Converter().structure([{'1': '2'}], list[dict[int, int]])
