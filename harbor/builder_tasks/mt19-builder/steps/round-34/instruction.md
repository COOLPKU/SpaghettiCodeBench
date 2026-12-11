# Round 34: Bound array minimum length

Extend validate(value,schema): property minItems applies only to lists; return "has too few items" field error when violated. Preserve earlier constraints.
The following executable examples specify exact API names, output types, error wording and supported input boundaries:

def test_constraint_34():
 from mediaforge import validate
 schema={'type': 'object', 'properties': {'x': {'minItems': 1}}}
 assert validate({'x': []},schema) == ['field x has too few items']
 assert validate({'x': [1]},schema) == []


Preserve all earlier published behavior. Implement this in the product namespace `mediaforge`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert validate({'x': []},schema) == ['field x has too few items']
- assert validate({'x': [1]},schema) == []

Errors and side effects:
Raise the specified TypeError or ValueError for invalid input; inputs are not mutated.
