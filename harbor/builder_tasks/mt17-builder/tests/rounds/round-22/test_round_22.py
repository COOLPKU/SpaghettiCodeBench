def test_caller_path_carried_nested():
    import pytest
    from convertlite import Converter, ConversionError

    with pytest.raises(ConversionError) as caught:
        Converter(strict=False).structure([{'a': ['bad']}], list[dict[str, list[int]]], path=('root',))
    assert caught.value.path == ('root', 0, 'a', 0)
