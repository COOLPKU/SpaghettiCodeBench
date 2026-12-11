import math
import pytest

def test_shannon_entropy():
    from statekind import shannon_entropy
    assert shannon_entropy([0.5,0.5]) == 1
    assert shannon_entropy([1,0]) == 0
