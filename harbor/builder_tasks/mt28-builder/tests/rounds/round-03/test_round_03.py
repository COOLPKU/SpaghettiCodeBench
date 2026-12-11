import math
import pytest

def test_distribution_overlap():
    from statekind import distribution_overlap
    assert distribution_overlap([1,0], [0.25,0.75]) == 0.25
    with pytest.raises(ValueError): distribution_overlap([1], [0.5,0.5])
