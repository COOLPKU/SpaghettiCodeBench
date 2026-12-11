import pytest

def test_round_behavior():
    from constraint_compare import ConstraintRecord, compare, ConstraintCompareError
    with pytest.raises(ConstraintCompareError,match='origin'): compare([], [ConstraintRecord('x','a','t',origin='reflected')])
