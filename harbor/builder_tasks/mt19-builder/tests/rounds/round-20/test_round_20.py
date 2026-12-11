def test_20():
 from mediaforge import validate
 assert validate({'x':'c'},{'type':'object','properties':{'x':{'enum':['a','b']}}}) == ['field x is not an allowed value']
 assert validate({'x':'a'}, {'type':'object','properties':{'x':{'enum':['a','b']}}}) == []
