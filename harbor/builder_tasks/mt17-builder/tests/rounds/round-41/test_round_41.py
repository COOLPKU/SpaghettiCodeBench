def test_roundtrip_set_target():
    from convertlite import Converter

    assert Converter(strict=False).roundtrip([1, 1], set[int]) == [1]
    assert sorted(Converter(strict=False).roundtrip((1, 2), set[int])) == [1, 2]
