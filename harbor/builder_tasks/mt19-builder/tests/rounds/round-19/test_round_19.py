def test_19():
 from mediaforge import validate
 assert validate({'x':None},{'type':'object','properties':{'x':{'type':'null'}}}) == []
 assert validate({'x':0}, {'type':'object','properties':{'x':{'type':'null'}}}) == ['field x must be null']
