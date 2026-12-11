import pytest

def test_round_behavior():
    from constraint_compare import ConstraintRecord, compare, ConstraintCompareError
    for result in ('', None, b'ck_x', 0, 17, [], object()):
        with pytest.raises(ConstraintCompareError):
            compare([], [ConstraintRecord('x','a','t',origin='metadata')], name_normalizer=lambda name, value=result: value)
    assert compare([], [ConstraintRecord('x','a','t',origin='metadata')], name_normalizer=lambda name: 'ck_x')
