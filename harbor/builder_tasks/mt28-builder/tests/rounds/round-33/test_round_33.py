import math
import pytest

def test_permutation_stochastic():
    from statekind import permutation_stochastic
    assert permutation_stochastic([1,0]) == [[0.0,1.0],[1.0,0.0]]
    with pytest.raises(ValueError): permutation_stochastic([0,0])
