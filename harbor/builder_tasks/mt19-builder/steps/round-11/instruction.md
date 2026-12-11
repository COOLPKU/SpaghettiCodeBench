# Round 11: Validate response negotiation

Add require_response_type(available, accept): return the negotiated representation, or raise ValueError when no offered representation is acceptable.
Add require_response_type(available, accept), raising ValueError when no representation is acceptable.
The following executable examples specify exact API names, output types, error wording and supported input boundaries:

def test_11():
 from mediaforge import require_response_type
 assert require_response_type(['application/json'],'*/*') == 'application/json'

The following additional probe is part of the same round behavior:
- import pytest; with pytest.raises(ValueError): require_response_type(['text/plain'], 'application/json')

Preserve all earlier published behavior. Implement this in the product namespace `mediaforge`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert require_response_type(['application/json'],'*/*') == 'application/json'

Errors and side effects:
Raise the specified TypeError or ValueError for invalid input; inputs are not mutated.
