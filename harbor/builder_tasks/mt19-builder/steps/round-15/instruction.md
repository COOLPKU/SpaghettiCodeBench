# Round 15: Validate string fields

properties schemas with type string reject non-strings.
The following executable examples specify exact API names, output types, error wording and supported input boundaries:

def test_15():
 from mediaforge import validate
 assert validate({'name':4},{'type':'object','properties':{'name':{'type':'string'}}}) == ['field name must be string']

The following additional probe is part of the same round behavior:
- assert validate({'name':'Ada'}, {'type':'object','properties':{'name':{'type':'string'}}}) == []

Preserve all earlier published behavior. Implement this in the product namespace `mediaforge`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert validate({'name':4},{'type':'object','properties':{'name':{'type':'string'}}}) == ['field name must be string']

Errors and side effects:
Raise the specified TypeError or ValueError for invalid input; inputs are not mutated.
