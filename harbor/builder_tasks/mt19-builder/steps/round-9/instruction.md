# Round 9: Dispatch JSON content type

Add accepts_json(media_type): return True when the concrete media type matches application/json or application/*+json, otherwise False. Malformed media types propagate parser errors.
Add accepts_json(media_type) true for application/json or any application/*+json.
The following executable examples specify exact API names, output types, error wording and supported input boundaries:

def test_9():
 from mediaforge import accepts_json
 assert accepts_json('application/problem+json')

The following additional probe is part of the same round behavior:
- assert not accepts_json('text/plain')

Preserve all earlier published behavior. Implement this in the product namespace `mediaforge`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert accepts_json('application/problem+json')

Errors and side effects:
Raise the specified TypeError or ValueError for invalid input; inputs are not mutated.
