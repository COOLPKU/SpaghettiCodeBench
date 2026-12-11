import math
import pytest

def test_output_entropy():
    from statekind import output_entropy
    assert output_entropy([[0.5],[0.5]],[1]) == 1
    assert output_entropy([[1,0],[0,1]],[1,0]) == 0
