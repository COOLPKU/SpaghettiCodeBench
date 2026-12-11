def test_round_behavior():
    from constraint_compare import ConstraintRecord, compare
    assert compare([ConstraintRecord('x','a > 0','t',origin='reflected')], []) == [{'action':'drop','schema':None,'table':'t','name':'x','sql':'a > 0'}]
