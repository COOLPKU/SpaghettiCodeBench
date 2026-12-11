def test_generator_accepts_iterators():
    import pytest
    from typing import Generator
    from convertlite import Converter, ConversionError

    consumed = []

    def values():
        for value in ('1', '2'):
            consumed.append(value)
            yield value

    result = Converter(strict=False).structure(values(), Generator[int, None, None])
    assert list(result) == [1, 2]
    assert consumed == ['1', '2']
    with pytest.raises(ConversionError):
        Converter().structure(3, Generator[int, None, None])
