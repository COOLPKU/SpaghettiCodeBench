import pytest

def test_round_behavior():
    from constraint_compare import ConstraintRecord, compare, ConstraintCompareError
    with pytest.raises(ConstraintCompareError): compare([],[],compare_checks=1)
