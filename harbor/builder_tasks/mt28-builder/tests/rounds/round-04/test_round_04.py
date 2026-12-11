import math
import pytest

def test_classical_fidelity():
    from statekind import classical_fidelity
    assert math.isclose(classical_fidelity([1,0], [0.25,0.75]), 0.5)
    assert classical_fidelity([0.2,0.8], [0.2,0.8]) == 1.0
