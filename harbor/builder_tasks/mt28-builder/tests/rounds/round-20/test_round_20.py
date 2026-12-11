import math
import pytest

def test_diagonal_fidelity():
    from statekind import diagonal_fidelity
    assert diagonal_fidelity([1,0],[0.25,0.75]) == 0.5
    assert diagonal_fidelity([0.2,0.8],[0.2,0.8]) == 1
