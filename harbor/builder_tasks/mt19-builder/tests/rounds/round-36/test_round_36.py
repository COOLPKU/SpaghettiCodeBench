def test_constraint_36():
 from mediaforge import validate
 schema={'type': 'object', 'properties': {'x': {'pattern': '^A[0-9]$'}}}
 assert validate({'x': 'bad'},schema) == ['field x does not match pattern']
 assert validate({'x': 'A1'},schema) == []
