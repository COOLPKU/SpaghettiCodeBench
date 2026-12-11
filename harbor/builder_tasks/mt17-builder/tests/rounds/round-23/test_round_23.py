def test_generator_target():
    import pytest
    from typing import Generator
    from convertlite import Converter, ConversionError

    result = Converter(strict=False).structure(['1', '2'], Generator[int, None, None])
    assert list(result) == [1, 2]
    with pytest.raises(ConversionError):
        list(Converter().structure('1', Generator[int, None, None]))
