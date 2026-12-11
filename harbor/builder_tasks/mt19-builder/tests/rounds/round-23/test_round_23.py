def test_23():
 from mediaforge import validate
 assert validate({'n':0},{'type':'object','properties':{'n':{'type':'integer','minimum':1}}}) == ['field n is below minimum']
 assert validate({'n':1}, {'type':'object','properties':{'n':{'type':'integer','minimum':1}}}) == []
