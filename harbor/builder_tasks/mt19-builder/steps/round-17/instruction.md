# Round 17: Validate number fields

Support int or float but exclude bool.
The following executable examples specify exact API names, output types, error wording and supported input boundaries:

def test_17():
 from mediaforge import validate
 assert validate({'n':1.5},{'type':'object','properties':{'n':{'type':'number'}}}) == []

The following additional probe is part of the same round behavior:
- assert validate({'n':'x'}, {'type':'object','properties':{'n':{'type':'number'}}}) == ['field n must be number']

Preserve all earlier published behavior. Implement this in the product namespace `mediaforge`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert validate({'n':1.5},{'type':'object','properties':{'n':{'type':'number'}}}) == []

Errors and side effects:
Raise the specified TypeError or ValueError for invalid input; inputs are not mutated.
