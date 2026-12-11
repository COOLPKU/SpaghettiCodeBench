import math
import pytest

def test_stochastic_power():
    from statekind import stochastic_power
    assert stochastic_power([[0,1],[1,0]],0) == [[1.0,0.0],[0.0,1.0]]
    assert stochastic_power([[0,1],[1,0]],2) == [[1,0],[0,1]]
    with pytest.raises(ValueError): stochastic_power([[1]],[True])
