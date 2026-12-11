import pytest

def test_round_behavior():
    from constraint_compare import ConstraintRecord, compare, ConstraintCompareError
    r=[ConstraintRecord('x','deleted ISNULL','t',origin='reflected')]; m=[ConstraintRecord('x','deleted IS NULL','t',origin='metadata')]; assert compare(r,m,compare_sql=True,dialect='sqlite') == []
    r=[ConstraintRecord('x',"name = 'ISNULL'",'t',origin='reflected')]; m=[ConstraintRecord('x',"name = 'IS NULL'",'t',origin='metadata')]; assert compare(r,m,compare_sql=True,dialect='sqlite') != []
