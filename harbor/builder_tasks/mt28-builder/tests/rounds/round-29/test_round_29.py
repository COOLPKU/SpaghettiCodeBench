import math
import pytest

def test_validate_stochastic():
    from statekind import validate_stochastic
    assert validate_stochastic([[1,0],[0,1]]) == [[1.0,0.0],[0.0,1.0]]
    assert validate_stochastic([[0.2],[0.8]]) == [[0.2],[0.8]]
    with pytest.raises(ValueError): validate_stochastic([[0.5,0.5]])
