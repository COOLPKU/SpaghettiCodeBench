# Round 2: Format Content-Type parameters

Add format_content_type(type, parameters) with lowercase names, insertion order, token or escaped quoted values.
The following executable examples specify exact API names, output types, error wording and supported input boundaries:

def test_format_round_trip():
 from mediaforge import format_content_type,parse_content_type
 assert parse_content_type(format_content_type('Text/Plain', {'x':'a;b'})) == ('text/plain',{'x':'a;b'})


Preserve all earlier published behavior. Implement this in the product namespace `mediaforge`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert parse_content_type(format_content_type('Text/Plain', {'x':'a;b'})) == ('text/plain',{'x':'a;b'})

Errors and side effects:
Raise the specified TypeError or ValueError for invalid input; inputs are not mutated.
