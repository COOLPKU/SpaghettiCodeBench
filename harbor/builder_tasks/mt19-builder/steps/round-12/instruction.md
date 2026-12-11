# Round 12: Validate object schema shape

Add validate(value,schema) returning list of messages; schema type object requires dict.
The following executable examples specify exact API names, output types, error wording and supported input boundaries:

def test_12():
 from mediaforge import validate
 assert validate({}, {'type':'object'}) == []

The following additional probe is part of the same round behavior:
- assert validate([], {'type':'object'}) == ['expected object']

Preserve all earlier published behavior. Implement this in the product namespace `mediaforge`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert validate({}, {'type':'object'}) == []

Errors and side effects:
Raise the specified TypeError or ValueError for invalid input; inputs are not mutated.
