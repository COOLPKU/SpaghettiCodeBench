def test_round_behavior():
    from constraint_compare import ConstraintRecord, compare
    seen=[]; r=ConstraintRecord('x','a','t',origin='reflected'); m=ConstraintRecord('x','b','t',origin='metadata'); compare([r],[m],compare_checks=lambda c,rr,mm: seen.append((c.table,rr is r,mm is m))); assert seen==[('t',True,True)]
