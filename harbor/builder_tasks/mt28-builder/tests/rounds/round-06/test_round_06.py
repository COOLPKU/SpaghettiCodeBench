import math
import pytest

def test_euclidean_distance():
    from statekind import euclidean_distance
    assert math.isclose(euclidean_distance([1,0], [0,1]), math.sqrt(2))
    assert euclidean_distance([0.4,0.6], [0.4,0.6]) == 0
