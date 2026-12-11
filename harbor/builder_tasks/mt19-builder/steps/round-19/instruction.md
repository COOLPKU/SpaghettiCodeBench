# Round 19: Validate null fields

Support null type.
The following executable examples specify exact API names, output types, error wording and supported input boundaries:

def test_19():
 from mediaforge import validate
 assert validate({'x':None},{'type':'object','properties':{'x':{'type':'null'}}}) == []

The following additional probe is part of the same round behavior:
- assert validate({'x':0}, {'type':'object','properties':{'x':{'type':'null'}}}) == ['field x must be null']

Preserve all earlier published behavior. Implement this in the product namespace `mediaforge`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert validate({'x':None},{'type':'object','properties':{'x':{'type':'null'}}}) == []

Errors and side effects:
Raise the specified TypeError or ValueError for invalid input; inputs are not mutated.
