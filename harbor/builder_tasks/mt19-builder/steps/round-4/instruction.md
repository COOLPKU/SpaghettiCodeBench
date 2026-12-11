# Round 4: Match media ranges

Add is_media_type_compatible(actual, expected) for exact, type/*, */*, and type/*+suffix.
The following executable examples specify exact API names, output types, error wording and supported input boundaries:

def test_range_match():
 from mediaforge import is_media_type_compatible
 assert is_media_type_compatible('application/problem+json','application/*+json')
 assert not is_media_type_compatible('text/plain','application/*')


Preserve all earlier published behavior. Implement this in the product namespace `mediaforge`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert is_media_type_compatible('application/problem+json','application/*+json')
- assert not is_media_type_compatible('text/plain','application/*')

Errors and side effects:
Raise the specified TypeError or ValueError for invalid input; inputs are not mutated.
