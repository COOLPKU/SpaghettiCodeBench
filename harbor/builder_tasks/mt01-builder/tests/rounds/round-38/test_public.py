import pytest

def test_round_behavior():
    from constraint_compare import ConstraintRecord, compare, ConstraintCompareError
    r=[ConstraintRecord('x','amount = +7','t',origin='reflected')]; m=[ConstraintRecord('x','amount = 7','t',origin='metadata')]; assert compare(r,m,compare_sql=True,dialect='sqlite') == []
    r=[ConstraintRecord('x','name = +suffix','t',origin='reflected')]; m=[ConstraintRecord('x','name = suffix','t',origin='metadata')]; assert compare(r,m,compare_sql=True,dialect='sqlite') != []
