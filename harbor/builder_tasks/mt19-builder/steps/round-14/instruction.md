# Round 14: Reject unknown object fields

Schema additionalProperties false rejects undeclared keys.
The following executable examples specify exact API names, output types, error wording and supported input boundaries:

def test_14():
 from mediaforge import validate
 assert validate({'x':1},{'type':'object','properties':{},'additionalProperties':False}) == ['unknown field: x']

The following additional probe is part of the same round behavior:
- assert validate({'x':1}, {'type':'object','properties':{'x':{}}}) == []

Preserve all earlier published behavior. Implement this in the product namespace `mediaforge`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert validate({'x':1},{'type':'object','properties':{},'additionalProperties':False}) == ['unknown field: x']

Errors and side effects:
Raise the specified TypeError or ValueError for invalid input; inputs are not mutated.
