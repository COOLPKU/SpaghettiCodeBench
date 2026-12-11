def test_15():
 from mediaforge import validate
 assert validate({'name':4},{'type':'object','properties':{'name':{'type':'string'}}}) == ['field name must be string']
 assert validate({'name':'Ada'}, {'type':'object','properties':{'name':{'type':'string'}}}) == []
