# Round 16: Validate integer fields

Support integer type excluding bool.
The following executable examples specify exact API names, output types, error wording and supported input boundaries:

def test_16():
 from mediaforge import validate
 assert validate({'n':True},{'type':'object','properties':{'n':{'type':'integer'}}}) == ['field n must be integer']

The following additional probe is part of the same round behavior:
- assert validate({'n':2}, {'type':'object','properties':{'n':{'type':'integer'}}}) == []

Preserve all earlier published behavior. Implement this in the product namespace `mediaforge`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert validate({'n':True},{'type':'object','properties':{'n':{'type':'integer'}}}) == ['field n must be integer']

Errors and side effects:
Raise the specified TypeError or ValueError for invalid input; inputs are not mutated.
