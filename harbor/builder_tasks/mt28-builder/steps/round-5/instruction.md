# Round 5: Total variation distance

Add `total_variation(p, q)` as one half the L1 distance between valid equal-length probability vectors.

Preserve all earlier published behavior. Implement this in the product namespace `statekind`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert total_variation([1,0], [0.25,0.75]) == 0.75
- assert total_variation([0.3,0.7], [0.3,0.7]) == 0

Errors and side effects:
Raise ValueError for invalid inputs described above; do not mutate input sequences.
