def test_22():
 from mediaforge import validate
 assert validate({'s':'long'},{'type':'object','properties':{'s':{'type':'string','maxLength':2}}}) == ['field s is too long']
 assert validate({'s':'ab'}, {'type':'object','properties':{'s':{'type':'string','maxLength':2}}}) == []
