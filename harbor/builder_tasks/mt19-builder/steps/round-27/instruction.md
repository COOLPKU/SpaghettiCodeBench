# Round 27: Emit JSON response bytes

Add make_json_response(value, accept): negotiate application/json and return (selected media type, compact UTF-8 JSON bytes). Raise ValueError when no representation is acceptable.
Add make_json_response(value, accept), returning (selected type, UTF-8 JSON bytes), error when unacceptable.
The following executable examples specify exact API names, output types, error wording and supported input boundaries:

def test_27():
 from mediaforge import make_json_response
 assert make_json_response({"ok":True},"application/json")[1] == b"{\"ok\":true}"

The following additional probe is part of the same round behavior:
- import pytest; with pytest.raises(ValueError): make_json_response({}, 'text/plain')

Preserve all earlier published behavior. Implement this in the product namespace `mediaforge`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert make_json_response({"ok":True},"application/json")[1] == b"{\"ok\":true}"

Errors and side effects:
Raise the specified TypeError or ValueError for invalid input; inputs are not mutated.
