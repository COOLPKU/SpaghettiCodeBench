import pytest

def test_round_behavior():
    from constraint_compare import ConstraintRecord, compare, ConstraintCompareError
    r=[ConstraintRecord('x','amount /* note */ > 0','t',origin='reflected')]; m=[ConstraintRecord('x','amount > 0','t',origin='metadata')]; assert compare(r,m,compare_sql=True,dialect='sqlite') == []
    r=[ConstraintRecord('x',"code = 'a/*b*/'",'t',origin='reflected')]; m=[ConstraintRecord('x',"code = 'ab'",'t',origin='metadata')]; assert compare(r,m,compare_sql=True,dialect='sqlite') != []
