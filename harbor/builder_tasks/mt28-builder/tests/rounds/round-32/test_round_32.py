import math
import pytest

def test_identity_stochastic():
    from statekind import identity_stochastic
    assert identity_stochastic(2) == [[1.0,0.0],[0.0,1.0]]
    with pytest.raises(ValueError): identity_stochastic(0)
    with pytest.raises(ValueError): identity_stochastic(True)
