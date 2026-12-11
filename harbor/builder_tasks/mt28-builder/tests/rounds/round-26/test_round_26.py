import math
import pytest

def test_dephase_amplitudes():
    from statekind import dephase_amplitudes
    assert dephase_amplitudes([1/math.sqrt(2),1j/math.sqrt(2)]) == [0.4999999999999999,0.4999999999999999]
    assert dephase_amplitudes([1,0]) == [1,0]
