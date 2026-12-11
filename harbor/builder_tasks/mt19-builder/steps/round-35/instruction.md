# Round 35: Bound array maximum length

Extend validate(value,schema): property maxItems applies only to lists; return "has too many items" field error when violated. Preserve earlier constraints.
The following executable examples specify exact API names, output types, error wording and supported input boundaries:

def test_constraint_35():
 from mediaforge import validate
 schema={'type': 'object', 'properties': {'x': {'maxItems': 1}}}
 assert validate({'x': [1, 2]},schema) == ['field x has too many items']
 assert validate({'x': [1]},schema) == []


Preserve all earlier published behavior. Implement this in the product namespace `mediaforge`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert validate({'x': [1, 2]},schema) == ['field x has too many items']
- assert validate({'x': [1]},schema) == []

Errors and side effects:
Raise the specified TypeError or ValueError for invalid input; inputs are not mutated.
