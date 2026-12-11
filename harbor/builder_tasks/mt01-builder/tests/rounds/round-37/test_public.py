import pytest

def test_round_behavior():
    from constraint_compare import ConstraintRecord, compare, ConstraintCompareError
    r=[ConstraintRecord('x','ratio = 1e3','t',origin='reflected')]; m=[ConstraintRecord('x','ratio = 1000','t',origin='metadata')]; assert compare(r,m,compare_sql=True,dialect='sqlite') == []
    r=[ConstraintRecord('x','ratio = 1e','t',origin='reflected')]; m=[ConstraintRecord('x','ratio = 1','t',origin='metadata')]; assert compare(r,m,compare_sql=True,dialect='sqlite') != []
