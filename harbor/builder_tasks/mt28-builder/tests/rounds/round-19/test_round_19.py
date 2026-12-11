import math
import pytest

def test_diagonal_overlap():
    from statekind import diagonal_overlap
    assert diagonal_overlap([0.5,0.5],[0.5,0.5]) == 0.5
    assert diagonal_overlap([1,0],[0,1]) == 0
