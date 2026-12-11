# Round 11: Maximum outcome probability

Add `maximum_probability(p)` returning the largest coordinate in a valid distribution.

Preserve all earlier published behavior. Implement this in the product namespace `statekind`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert maximum_probability([0.1,0.6,0.3]) == 0.6
- assert maximum_probability([1]) == 1

Errors and side effects:
Raise ValueError for invalid inputs described above; do not mutate input sequences.
