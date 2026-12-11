import math
import pytest

def test_mix_distributions():
    from statekind import mix_distributions
    assert mix_distributions([[1,0],[0,1]],[0.25,0.75]) == [0.25,0.75]
    with pytest.raises(ValueError): mix_distributions([[1,0]],[0.5])
