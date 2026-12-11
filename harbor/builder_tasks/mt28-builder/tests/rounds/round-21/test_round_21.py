import math
import pytest

def test_diagonal_trace_distance():
    from statekind import diagonal_trace_distance
    assert diagonal_trace_distance([1,0],[0.25,0.75]) == 0.75
    assert diagonal_trace_distance([0.5,0.5],[0.5,0.5]) == 0
