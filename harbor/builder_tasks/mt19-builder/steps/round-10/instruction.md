# Round 10: Validate request media type

Add require_request_media_type(headers, supported): find Content-Type case-insensitively, raise ValueError when it is missing or incompatible with every supported type, otherwise return the original header value.
Add require_request_media_type(headers, supported), case-insensitive header names; raise ValueError if absent/unsupported.
The following executable examples specify exact API names, output types, error wording and supported input boundaries:

def test_10():
 from mediaforge import require_request_media_type
 assert require_request_media_type({'Content-Type':'application/json'},['application/json']) == 'application/json'

The following additional probe is part of the same round behavior:
- import pytest; with pytest.raises(ValueError): require_request_media_type({}, ['application/json'])

Preserve all earlier published behavior. Implement this in the product namespace `mediaforge`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert require_request_media_type({'Content-Type':'application/json'},['application/json']) == 'application/json'

Errors and side effects:
Raise the specified TypeError or ValueError for invalid input; inputs are not mutated.
