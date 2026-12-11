def test_set_target_accepts_tuples():
    from convertlite import Converter

    result = Converter().structure((1, 1), set[int])
    assert result == {1} and isinstance(result, set)
    assert Converter().structure((), set[int]) == set()
