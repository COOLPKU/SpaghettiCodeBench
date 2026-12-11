import math
import pytest

def test_diagonal_euclidean_distance():
    from statekind import diagonal_euclidean_distance
    assert math.isclose(diagonal_euclidean_distance([1,0],[0,1]), math.sqrt(2))
    assert diagonal_euclidean_distance([0.5,0.5],[0.5,0.5]) == 0
