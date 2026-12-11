import math
import pytest

def test_validate_distribution():
    from statekind import validate_distribution
    assert validate_distribution([0.25, 0.75]) == [0.25, 0.75]
    assert validate_distribution((1,)) == [1.0]
    with pytest.raises(ValueError): validate_distribution([0.2, 0.2])
