# Round 32: Read structured syntax suffix

Add media_type_suffix(value) returning final nonempty suffix after +, or None; ignore parameters.
The following executable examples specify exact API names, output types, error wording and supported input boundaries:

def test_suffix():
 from mediaforge import media_type_suffix
 assert media_type_suffix('application/vnd.x+json') == 'json'
 assert media_type_suffix('application/json') is None


Preserve all earlier published behavior. Implement this in the product namespace `mediaforge`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert media_type_suffix('application/vnd.x+json') == 'json'
- assert media_type_suffix('application/json') is None

Errors and side effects:
Raise the specified TypeError or ValueError for invalid input; inputs are not mutated.
