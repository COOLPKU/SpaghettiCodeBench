# Round 22: Validate string length maximum

maxLength applies to strings.
The following executable examples specify exact API names, output types, error wording and supported input boundaries:

def test_22():
 from mediaforge import validate
 assert validate({'s':'long'},{'type':'object','properties':{'s':{'type':'string','maxLength':2}}}) == ['field s is too long']

The following additional probe is part of the same round behavior:
- assert validate({'s':'ab'}, {'type':'object','properties':{'s':{'type':'string','maxLength':2}}}) == []

Preserve all earlier published behavior. Implement this in the product namespace `mediaforge`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert validate({'s':'long'},{'type':'object','properties':{'s':{'type':'string','maxLength':2}}}) == ['field s is too long']

Errors and side effects:
Raise the specified TypeError or ValueError for invalid input; inputs are not mutated.
