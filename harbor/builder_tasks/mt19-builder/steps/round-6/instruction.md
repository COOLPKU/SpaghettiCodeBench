# Round 6: Negotiate offered representation

Add negotiate_content_type(available, accept), rank by quality then specificity then offered order; return original offer or None.
The following executable examples specify exact API names, output types, error wording and supported input boundaries:

def test_negotiate():
 from mediaforge import negotiate_content_type
 assert negotiate_content_type(['text/plain','application/json'],'text/*;q=0.5,application/json') == 'application/json'


Preserve all earlier published behavior. Implement this in the product namespace `mediaforge`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert negotiate_content_type(['text/plain','application/json'],'text/*;q=0.5,application/json') == 'application/json'

Errors and side effects:
Raise the specified TypeError or ValueError for invalid input; inputs are not mutated.
