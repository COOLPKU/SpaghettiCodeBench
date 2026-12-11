def test_generator_conversion_is_lazy():
    import pytest
    from typing import Generator
    from convertlite import Converter, ConversionError

    result = Converter(strict=False).structure(['1', 'bad'], Generator[int, None, None])
    with pytest.raises(ConversionError):
        list(result)
    assert list(Converter(strict=False).structure(['1', '2'], Generator[int, None, None])) == [1, 2]
