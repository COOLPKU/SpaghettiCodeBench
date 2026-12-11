import pytest

def test_round_behavior():
    from constraint_compare import ConstraintRecord, compare, ConstraintCompareError
    with pytest.raises(ConstraintCompareError): compare([], [ConstraintRecord('A','a','t',origin='metadata'),ConstraintRecord('a','b','t',origin='metadata')],name_normalizer=str.casefold)
