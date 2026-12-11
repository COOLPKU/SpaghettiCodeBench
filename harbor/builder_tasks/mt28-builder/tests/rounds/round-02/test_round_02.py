import math
import pytest

def test_normalize_weights():
    from statekind import normalize_weights
    assert normalize_weights([2, 6]) == [0.25, 0.75]
    with pytest.raises(ValueError): normalize_weights([0, 0])
