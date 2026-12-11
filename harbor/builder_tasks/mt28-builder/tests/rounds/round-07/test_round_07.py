import math
import pytest

def test_purity():
    from statekind import purity
    assert purity([0.5,0.5]) == 0.5
    assert purity([1,0,0]) == 1
