def test_14():
 from mediaforge import validate
 assert validate({'x':1},{'type':'object','properties':{},'additionalProperties':False}) == ['unknown field: x']
 assert validate({'x':1}, {'type':'object','properties':{'x':{}}}) == []
