# Round 22: Diagonal-state Euclidean distance

Add `diagonal_euclidean_distance(a,b)` as the Frobenius distance between represented diagonal matrices.

Preserve all earlier published behavior. Implement this in the product namespace `statekind`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert math.isclose(diagonal_euclidean_distance([1,0],[0,1]), math.sqrt(2))
- assert diagonal_euclidean_distance([0.5,0.5],[0.5,0.5]) == 0

Errors and side effects:
Raise ValueError for invalid inputs described above; do not mutate input sequences.
