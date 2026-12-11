import pytest

def test_round_behavior():
    from constraint_compare import ConstraintRecord, compare, ConstraintCompareError
    r=[ConstraintRecord('x','a','t',origin='reflected'),ConstraintRecord('gone','a','t',origin='reflected')]; m=[ConstraintRecord('x','b','t',origin='metadata'),ConstraintRecord('new','c','t',origin='metadata')]; assert [x['action'] for x in compare(r,m,compare_checks=False)]==['drop','add']
