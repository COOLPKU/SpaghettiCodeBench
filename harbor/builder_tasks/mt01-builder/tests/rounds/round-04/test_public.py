def test_round_behavior():
    from constraint_compare import ConstraintRecord, compare
    out=compare([ConstraintRecord('x','a > 0','t',origin='reflected')], [ConstraintRecord('x','a >= 0','t',origin='metadata')]); assert [x['action'] for x in out] == ['drop','add'] and [x['sql'] for x in out] == ['a > 0','a >= 0']
