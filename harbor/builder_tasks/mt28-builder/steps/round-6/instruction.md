# Round 6: Euclidean distribution distance

Add `euclidean_distance(p, q)` returning the square-root sum of squared coordinate differences for valid equal-size distributions.

Preserve all earlier published behavior. Implement this in the product namespace `statekind`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert math.isclose(euclidean_distance([1,0], [0,1]), math.sqrt(2))
- assert euclidean_distance([0.4,0.6], [0.4,0.6]) == 0

Errors and side effects:
Raise ValueError for invalid inputs described above; do not mutate input sequences.
