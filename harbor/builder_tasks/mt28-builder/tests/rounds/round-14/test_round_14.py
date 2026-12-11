import math
import pytest

def test_pure_overlap():
    from statekind import pure_overlap
    assert pure_overlap([1,0], [0,1]) == 0
    assert math.isclose(pure_overlap([1,0], [1/math.sqrt(2),1/math.sqrt(2)]), 1/math.sqrt(2))
