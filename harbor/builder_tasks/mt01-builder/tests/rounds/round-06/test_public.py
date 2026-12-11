def test_round_behavior():
    from constraint_compare import ConstraintRecord, compare
    a=compare([], [ConstraintRecord('z','x','z',origin='metadata'),ConstraintRecord('a','x','a',origin='metadata')]); b=compare([], reversed([ConstraintRecord('z','x','z',origin='metadata'),ConstraintRecord('a','x','a',origin='metadata')])); assert a==b and [x['table'] for x in a]==['a','z']
