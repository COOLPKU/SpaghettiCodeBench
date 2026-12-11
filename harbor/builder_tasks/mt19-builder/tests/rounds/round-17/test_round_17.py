def test_17():
 from mediaforge import validate
 assert validate({'n':1.5},{'type':'object','properties':{'n':{'type':'number'}}}) == []
 assert validate({'n':'x'}, {'type':'object','properties':{'n':{'type':'number'}}}) == ['field n must be number']
