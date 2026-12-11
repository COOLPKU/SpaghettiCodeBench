# Round 24: Validate numeric maximum

maximum applies to numeric fields.
The following executable examples specify exact API names, output types, error wording and supported input boundaries:

def test_24():
 from mediaforge import validate
 assert validate({'n':4},{'type':'object','properties':{'n':{'type':'number','maximum':3}}}) == ['field n is above maximum']

The following additional probe is part of the same round behavior:
- assert validate({'n':3}, {'type':'object','properties':{'n':{'type':'number','maximum':3}}}) == []

Preserve all earlier published behavior. Implement this in the product namespace `mediaforge`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert validate({'n':4},{'type':'object','properties':{'n':{'type':'number','maximum':3}}}) == ['field n is above maximum']

Errors and side effects:
Raise the specified TypeError or ValueError for invalid input; inputs are not mutated.
