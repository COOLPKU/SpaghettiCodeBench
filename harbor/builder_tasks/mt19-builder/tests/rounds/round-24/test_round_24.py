def test_24():
 from mediaforge import validate
 assert validate({'n':4},{'type':'object','properties':{'n':{'type':'number','maximum':3}}}) == ['field n is above maximum']
 assert validate({'n':3}, {'type':'object','properties':{'n':{'type':'number','maximum':3}}}) == []
