def test_16():
 from mediaforge import validate
 assert validate({'n':True},{'type':'object','properties':{'n':{'type':'integer'}}}) == ['field n must be integer']
 assert validate({'n':2}, {'type':'object','properties':{'n':{'type':'integer'}}}) == []
