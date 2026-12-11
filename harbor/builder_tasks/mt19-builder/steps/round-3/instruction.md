# Round 3: Parse weighted Accept ranges

Add parse_accept(None or header), default */*; preserve range order and q, support q 0..1 to 3 decimals.
The following executable examples specify exact API names, output types, error wording and supported input boundaries:

def test_accept_ranges():
 from mediaforge import parse_accept
 assert parse_accept('application/json;q=0.25, text/*') == [('application/json',.25),('text/*',1.)]


Preserve all earlier published behavior. Implement this in the product namespace `mediaforge`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert parse_accept('application/json;q=0.25, text/*') == [('application/json',.25),('text/*',1.)]

Errors and side effects:
Raise the specified TypeError or ValueError for invalid input; inputs are not mutated.
