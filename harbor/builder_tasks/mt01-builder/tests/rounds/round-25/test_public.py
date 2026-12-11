import pytest

def test_round_behavior():
    from constraint_compare import ConstraintRecord, compare, ConstraintCompareError
    r=[ConstraintRecord('x','AMOUNT > 0','t',origin='reflected')]; m=[ConstraintRecord('x','amount > 0','t',origin='metadata')]; assert compare(r,m,compare_sql=True,dialect='sqlite') == []
    r=[ConstraintRecord('x',"name = 'ABC'",'t',origin='reflected')]; m=[ConstraintRecord('x',"name = 'abc'",'t',origin='metadata')]; assert compare(r,m,compare_sql=True,dialect='sqlite') != []
