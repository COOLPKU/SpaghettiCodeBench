import math
import pytest

def test_apply_stochastic():
    from statekind import apply_stochastic
    assert apply_stochastic([[0,1],[1,0]],[0.8,0.2]) == [0.2,0.8]
    assert apply_stochastic([[0.2],[0.8]],[1]) == [0.2,0.8]
