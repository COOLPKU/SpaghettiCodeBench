import pytest

def test_round_behavior():
    from constraint_compare import ConstraintRecord, compare, ConstraintCompareError
    out=compare([ConstraintRecord('CK_X','a','t',origin='reflected')],[ConstraintRecord('ck_x','b','t',origin='metadata')],name_normalizer=str.casefold); assert [x['name'] for x in out]==['CK_X','ck_x']
