import math
import pytest

def test_diagonal_entropy():
    from statekind import diagonal_entropy
    assert diagonal_entropy([0.5,0.5]) == 1
    assert diagonal_entropy([1,0]) == 0
