import math
import pytest

def test_renyi_entropy():
    from statekind import shannon_entropy, renyi_entropy
    assert renyi_entropy([0.5,0.5], 2) == 1
    assert renyi_entropy([0.25,0.75], 1) == shannon_entropy([0.25,0.75])
    with pytest.raises(ValueError): renyi_entropy([1], 0)
