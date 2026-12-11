def test_round_behavior():
    from constraint_compare import ConstraintRecord, compare
    out=compare([ConstraintRecord('x','a > 0','t','s','reflected')], [ConstraintRecord('x','a >= 0','t','s','metadata')]); assert all(set(x)=={'action','schema','table','name','sql'} and x['schema']=='s' and x['table']=='t' for x in out)
