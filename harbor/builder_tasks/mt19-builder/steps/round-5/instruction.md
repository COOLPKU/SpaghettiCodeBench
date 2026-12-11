# Round 5: Compute effective Accept quality

Add media_type_quality(candidate, accept), choosing quality at highest specificity; first equal-specificity entry wins.
The following executable examples specify exact API names, output types, error wording and supported input boundaries:

def test_specific_quality():
 from mediaforge import media_type_quality
 assert media_type_quality('application/json','*/*;q=1,application/json;q=0') == 0


Preserve all earlier published behavior. Implement this in the product namespace `mediaforge`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert media_type_quality('application/json','*/*;q=1,application/json;q=0') == 0

Errors and side effects:
Raise the specified TypeError or ValueError for invalid input; inputs are not mutated.
