import math
import pytest

def test_diagonal_purity():
    from statekind import diagonal_purity
    assert diagonal_purity([0.5,0.5]) == 0.5
    assert diagonal_purity([1,0]) == 1
