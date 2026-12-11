# Round 13: Require object fields

Object schema required list emits one error for each missing field.
The following executable examples specify exact API names, output types, error wording and supported input boundaries:

def test_13():
 from mediaforge import validate
 assert validate({}, {'type':'object','required':['id']}) == ['missing required field: id']

The following additional probe is part of the same round behavior:
- assert validate({'id':1}, {'type':'object','required':['id']}) == []

Preserve all earlier published behavior. Implement this in the product namespace `mediaforge`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert validate({}, {'type':'object','required':['id']}) == ['missing required field: id']

Errors and side effects:
Raise the specified TypeError or ValueError for invalid input; inputs are not mutated.
