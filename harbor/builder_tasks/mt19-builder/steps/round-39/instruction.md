# Round 39: Report response byte length

success_response(value,accept) additionally includes Content-Length as decimal UTF-8 body byte count.
The following executable examples specify exact API names, output types, error wording and supported input boundaries:

def test_content_length():
 from mediaforge import success_response
 status,headers,body=success_response({'é':1},'application/json')
 assert body == '{"é":1}'.encode('utf-8')
 assert headers['Content-Length'] == str(len(body))

The following additional probe is part of the same round behavior:
- assert success_response({}, 'application/json')[1]['Content-Length'] == '2'

Preserve all earlier published behavior. Implement this in the product namespace `mediaforge`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert body == '{"é":1}'.encode('utf-8')
- assert headers['Content-Length'] == str(len(body))

Errors and side effects:
Raise the specified TypeError or ValueError for invalid input; inputs are not mutated.
