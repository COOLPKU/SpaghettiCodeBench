import math
import pytest

def test_diagonal_renyi_entropy():
    from statekind import diagonal_entropy, diagonal_renyi_entropy
    assert diagonal_renyi_entropy([0.5,0.5],2) == 1
    assert diagonal_renyi_entropy([0.25,0.75],1) == diagonal_entropy([0.25,0.75])
