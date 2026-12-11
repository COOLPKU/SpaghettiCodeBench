import math
import pytest

def test_pure_trace_distance():
    from statekind import pure_trace_distance
    assert pure_trace_distance([1,0], [0,1]) == 1
    assert pure_trace_distance([1,0], [1,0]) == 0
