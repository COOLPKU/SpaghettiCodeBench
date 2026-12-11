def test_21():
 from mediaforge import validate
 assert validate({'s':'a'},{'type':'object','properties':{'s':{'type':'string','minLength':2}}}) == ['field s is too short']
 assert validate({'s':'ab'}, {'type':'object','properties':{'s':{'type':'string','minLength':2}}}) == []
