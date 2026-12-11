import math
import pytest

def test_channel_output():
    from statekind import channel_output
    assert channel_output([[0,1],[1,0]],[1,0]) == [0,1]
    with pytest.raises(ValueError): channel_output([[1,0]],[1,0])
