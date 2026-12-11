import math
import pytest

def test_pure_fidelity():
    from statekind import pure_fidelity
    assert pure_fidelity([1,0], [0,1]) == 0
    assert math.isclose(pure_fidelity([1,0], [1/math.sqrt(2),1/math.sqrt(2)]), 0.5)
