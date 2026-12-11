def test_round_behavior():
    from constraint_compare import ConstraintRecord, compare
    assert compare([ConstraintRecord('x','a > 0','t',origin='reflected')], [ConstraintRecord('x','a > 0','t',origin='metadata')]) == []
    assert len(compare([ConstraintRecord('x','a > 0','t',origin='reflected')], [ConstraintRecord('x','a > 0','u',origin='metadata')])) == 2
