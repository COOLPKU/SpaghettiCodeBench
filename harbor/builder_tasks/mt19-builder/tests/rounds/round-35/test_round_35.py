def test_constraint_35():
 from mediaforge import validate
 schema={'type': 'object', 'properties': {'x': {'maxItems': 1}}}
 assert validate({'x': [1, 2]},schema) == ['field x has too many items']
 assert validate({'x': [1]},schema) == []
