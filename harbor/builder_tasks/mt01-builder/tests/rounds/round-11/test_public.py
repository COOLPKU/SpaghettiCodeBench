import pytest

def test_round_behavior():
    from constraint_compare import ConstraintRecord, compare, ConstraintCompareError
    r=ConstraintRecord('x','a','t',origin='reflected'); m=ConstraintRecord('x','a','t',origin='metadata'); assert [x['action'] for x in compare([r],[m],compare_checks=lambda *args: True)] == ['drop','add']
