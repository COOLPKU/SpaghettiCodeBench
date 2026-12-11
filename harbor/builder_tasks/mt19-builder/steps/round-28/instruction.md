# Round 28: Build request error response

Add error_response(message): return (400, {"Content-Type": "application/json"}, compact UTF-8 JSON object with the single key "error").
Add error_response(message), deterministic JSON status/header/body tuple.
The following executable examples specify exact API names, output types, error wording and supported input boundaries:

def test_28():
 from mediaforge import error_response
 assert error_response("bad")[0] == 400

The following additional probe is part of the same round behavior:
- assert error_response('x') == (400, {'Content-Type':'application/json'}, b'{"error":"x"}')

Preserve all earlier published behavior. Implement this in the product namespace `mediaforge`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert error_response("bad")[0] == 400

Errors and side effects:
Raise the specified TypeError or ValueError for invalid input; inputs are not mutated.
