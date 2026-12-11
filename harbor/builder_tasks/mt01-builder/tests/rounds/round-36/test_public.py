import pytest

def test_round_behavior():
    from constraint_compare import ConstraintRecord, compare, ConstraintCompareError
    r=[ConstraintRecord('x','ratio < .5','t',origin='reflected')]; m=[ConstraintRecord('x','ratio < 0.5','t',origin='metadata')]; assert compare(r,m,compare_sql=True,dialect='sqlite') == []
    r=[ConstraintRecord('x','ratio = .','t',origin='reflected')]; m=[ConstraintRecord('x','ratio = 0.','t',origin='metadata')]; assert compare(r,m,compare_sql=True,dialect='sqlite') != []
