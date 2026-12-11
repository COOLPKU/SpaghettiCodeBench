import math
import pytest

def test_support_size():
    from statekind import support_size
    assert support_size([0.5,0.5,0]) == 2
    assert support_size([0.01,0.99], tol=0.01) == 1
