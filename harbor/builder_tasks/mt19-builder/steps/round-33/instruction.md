# Round 33: Edit media parameters

Add replace_content_type_parameters(value, updates); lowercase names; None removes a parameter, new parameters append.
The following executable examples specify exact API names, output types, error wording and supported input boundaries:

def test_replace():
 from mediaforge import replace_content_type_parameters
 assert replace_content_type_parameters('text/plain; a=1;b=2',{'A':None,'b':'3'}) == 'text/plain; b=3'

The following additional probe is part of the same round behavior:
- assert replace_content_type_parameters('text/plain', {'charset':'utf-8'}) == 'text/plain; charset=utf-8'

Preserve all earlier published behavior. Implement this in the product namespace `mediaforge`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert replace_content_type_parameters('text/plain; a=1;b=2',{'A':None,'b':'3'}) == 'text/plain; b=3'

Errors and side effects:
Raise the specified TypeError or ValueError for invalid input; inputs are not mutated.
