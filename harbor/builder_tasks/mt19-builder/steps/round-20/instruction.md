# Round 20: Validate enum values

Property enum restricts values to a listed sequence.
The following executable examples specify exact API names, output types, error wording and supported input boundaries:

def test_20():
 from mediaforge import validate
 assert validate({'x':'c'},{'type':'object','properties':{'x':{'enum':['a','b']}}}) == ['field x is not an allowed value']

The following additional probe is part of the same round behavior:
- assert validate({'x':'a'}, {'type':'object','properties':{'x':{'enum':['a','b']}}}) == []

Preserve all earlier published behavior. Implement this in the product namespace `mediaforge`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert validate({'x':'c'},{'type':'object','properties':{'x':{'enum':['a','b']}}}) == ['field x is not an allowed value']

Errors and side effects:
Raise the specified TypeError or ValueError for invalid input; inputs are not mutated.
