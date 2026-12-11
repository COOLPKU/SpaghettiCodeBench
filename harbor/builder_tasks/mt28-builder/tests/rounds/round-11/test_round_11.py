import math
import pytest

def test_maximum_probability():
    from statekind import maximum_probability
    assert maximum_probability([0.1,0.6,0.3]) == 0.6
    assert maximum_probability([1]) == 1
