import pytest

def test_round_behavior():
    from constraint_compare import ConstraintRecord, compare, ConstraintCompareError
    r=[ConstraintRecord('x','deleted NOTNULL','t',origin='reflected')]; m=[ConstraintRecord('x','deleted IS NOT NULL','t',origin='metadata')]; assert compare(r,m,compare_sql=True,dialect='sqlite') == []
    r=[ConstraintRecord('x',"name = 'NOTNULL'",'t',origin='reflected')]; m=[ConstraintRecord('x',"name = 'IS NOT NULL'",'t',origin='metadata')]; assert compare(r,m,compare_sql=True,dialect='sqlite') != []
