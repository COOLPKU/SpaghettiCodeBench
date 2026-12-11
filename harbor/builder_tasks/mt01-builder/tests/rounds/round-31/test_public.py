import pytest

def test_round_behavior():
    from constraint_compare import ConstraintRecord, compare, ConstraintCompareError
    r=[ConstraintRecord('x','"a""b" = 1','t',origin='reflected')]
    m=[ConstraintRecord('x','"a""b"=1','t',origin='metadata')]
    assert compare(r,m,compare_sql=True,dialect='sqlite') == []
    bad=[ConstraintRecord('x','"unterminated','t',origin='reflected')]
    with pytest.raises(ConstraintCompareError): compare(bad,m,compare_sql=True,dialect='sqlite')
