import math
import pytest

def test_phase_equivalent():
    from statekind import phase_equivalent
    assert phase_equivalent([1,0], [1j,0])
    assert not phase_equivalent([1,0], [0,1])
