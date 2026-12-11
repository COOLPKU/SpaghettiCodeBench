# Round 29: Build success response

Add success_response(value, accept): return (200, {"Content-Type": negotiated type}, compact UTF-8 JSON body).
Add success_response(value, accept), status 200 with negotiated content-type and JSON body.
The following executable examples specify exact API names, output types, error wording and supported input boundaries:

def test_29():
 from mediaforge import success_response
 assert success_response({},"*/*")[0] == 200

The following additional probe is part of the same round behavior:
- assert success_response({'ok':1}, '*/*')[2] == b'{"ok":1}'; assert success_response({}, 'application/json')[1]['Content-Type'] == 'application/json'

Preserve all earlier published behavior. Implement this in the product namespace `mediaforge`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert success_response({},"*/*")[0] == 200

Errors and side effects:
Raise the specified TypeError or ValueError for invalid input; inputs are not mutated.
