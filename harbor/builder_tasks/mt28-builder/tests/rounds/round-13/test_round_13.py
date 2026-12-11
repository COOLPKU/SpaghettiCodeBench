import math
import pytest

def test_validate_amplitudes():
    from statekind import validate_amplitudes
    assert validate_amplitudes([1,0]) == [1+0j, 0j]
    assert validate_amplitudes([1/math.sqrt(2), 1j/math.sqrt(2)])
    with pytest.raises(ValueError): validate_amplitudes([2])
