def test_12():
 from mediaforge import validate
 assert validate({}, {'type':'object'}) == []
 assert validate([], {'type':'object'}) == ['expected object']
