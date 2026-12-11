# Round 23: Validate numeric minimum

minimum applies to numeric fields.
The following executable examples specify exact API names, output types, error wording and supported input boundaries:

def test_23():
 from mediaforge import validate
 assert validate({'n':0},{'type':'object','properties':{'n':{'type':'integer','minimum':1}}}) == ['field n is below minimum']

The following additional probe is part of the same round behavior:
- assert validate({'n':1}, {'type':'object','properties':{'n':{'type':'integer','minimum':1}}}) == []

Preserve all earlier published behavior. Implement this in the product namespace `mediaforge`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert validate({'n':0},{'type':'object','properties':{'n':{'type':'integer','minimum':1}}}) == ['field n is below minimum']

Errors and side effects:
Raise the specified TypeError or ValueError for invalid input; inputs are not mutated.
