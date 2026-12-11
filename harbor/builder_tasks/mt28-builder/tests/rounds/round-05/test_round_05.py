import math
import pytest

def test_total_variation():
    from statekind import total_variation
    assert total_variation([1,0], [0.25,0.75]) == 0.75
    assert total_variation([0.3,0.7], [0.3,0.7]) == 0
