# Round 18: Validate boolean fields

Support boolean type.
The following executable examples specify exact API names, output types, error wording and supported input boundaries:

def test_18():
 from mediaforge import validate
 assert validate({'ok':1},{'type':'object','properties':{'ok':{'type':'boolean'}}}) == ['field ok must be boolean']

The following additional probe is part of the same round behavior:
- assert validate({'ok':True}, {'type':'object','properties':{'ok':{'type':'boolean'}}}) == []

Preserve all earlier published behavior. Implement this in the product namespace `mediaforge`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert validate({'ok':1},{'type':'object','properties':{'ok':{'type':'boolean'}}}) == ['field ok must be boolean']

Errors and side effects:
Raise the specified TypeError or ValueError for invalid input; inputs are not mutated.
