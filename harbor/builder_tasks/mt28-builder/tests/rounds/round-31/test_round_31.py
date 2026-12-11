import math
import pytest

def test_compose_stochastic():
    from statekind import compose_stochastic
    assert compose_stochastic([[0,1],[1,0]],[[0,1],[1,0]]) == [[1,0],[0,1]]
    assert compose_stochastic([[0.2],[0.8]],[[1]]) == [[0.2],[0.8]]
