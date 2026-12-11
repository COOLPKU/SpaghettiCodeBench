import math
import pytest

def test_min_entropy():
    from statekind import min_entropy
    assert min_entropy([0.5,0.5]) == 1
    assert min_entropy([1,0]) == 0
