import math
import pytest

def test_relative_entropy():
    from statekind import relative_entropy
    assert relative_entropy([0.5,0.5],[0.25,0.75]) > 0
    assert math.isinf(relative_entropy([1,0],[0,1]))
    assert relative_entropy([0.2,0.8],[0.2,0.8]) == 0
