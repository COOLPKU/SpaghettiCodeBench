def test_round_behavior():
    from constraint_compare import ConstraintRecord, compare
    assert compare([], [ConstraintRecord('x','CHECK (a > 0)','t',origin='metadata')]) == [{'action':'add','schema':None,'table':'t','name':'x','sql':'CHECK (a > 0)'}]
