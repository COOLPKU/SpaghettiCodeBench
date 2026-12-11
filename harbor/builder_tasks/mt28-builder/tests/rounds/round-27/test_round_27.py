import math
import pytest

def test_measurement_probabilities():
    from statekind import measurement_probabilities
    assert measurement_probabilities([0,1]) == [0,1]
    assert math.isclose(sum(measurement_probabilities([1/math.sqrt(2),1j/math.sqrt(2)])),1)
