def test_constraint_34():
 from mediaforge import validate
 schema={'type': 'object', 'properties': {'x': {'minItems': 1}}}
 assert validate({'x': []},schema) == ['field x has too few items']
 assert validate({'x': [1]},schema) == []
