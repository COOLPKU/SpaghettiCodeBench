import math
import pytest

def test_validate_diagonal_state():
    from statekind import validate_diagonal_state
    assert validate_diagonal_state([0.2,0.8]) == [0.2,0.8]
    with pytest.raises(ValueError): validate_diagonal_state([0.2,0.3])
