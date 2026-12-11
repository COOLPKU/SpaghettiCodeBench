# Round 1: Parse concrete media type

Add parse_content_type(value): lowercase concrete type/subtype and return (type, parameter dict); quoted parameters and last duplicate win. Reject wildcard, malformed and non-string input.
The following executable examples specify exact API names, output types, error wording and supported input boundaries:

def test_parse_content_type():
 from mediaforge import parse_content_type
 assert parse_content_type('Text/Plain; Charset="UTF-8"') == ('text/plain', {'charset':'UTF-8'})


Preserve all earlier published behavior. Implement this in the product namespace `mediaforge`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert parse_content_type('Text/Plain; Charset="UTF-8"') == ('text/plain', {'charset':'UTF-8'})

Errors and side effects:
Raise the specified TypeError or ValueError for invalid input; inputs are not mutated.
