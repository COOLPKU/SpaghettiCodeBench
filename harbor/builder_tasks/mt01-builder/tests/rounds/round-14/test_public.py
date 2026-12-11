import pytest

def test_round_behavior():
    from constraint_compare import ConstraintRecord, compare, ConstraintCompareError
    with pytest.raises(ConstraintCompareError,match='callback'): compare([ConstraintRecord('x','a','t',origin='reflected')],[ConstraintRecord('x','a','t',origin='metadata')],compare_checks=lambda *args: 1)
