# Round 36: Match string pattern

Extend validate(value,schema): property pattern applies only to strings with re.search; return "does not match pattern" field error when violated. Preserve earlier constraints.
The following executable examples specify exact API names, output types, error wording and supported input boundaries:

def test_constraint_36():
 from mediaforge import validate
 schema={'type': 'object', 'properties': {'x': {'pattern': '^A[0-9]$'}}}
 assert validate({'x': 'bad'},schema) == ['field x does not match pattern']
 assert validate({'x': 'A1'},schema) == []


Preserve all earlier published behavior. Implement this in the product namespace `mediaforge`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert validate({'x': 'bad'},schema) == ['field x does not match pattern']
- assert validate({'x': 'A1'},schema) == []

Errors and side effects:
Raise the specified TypeError or ValueError for invalid input; inputs are not mutated.
