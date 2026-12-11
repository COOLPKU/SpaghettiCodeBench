# Round 10: Distribution support size

Add `support_size(p, tol=0)` counting valid entries strictly greater than a finite nonnegative tolerance.

Preserve all earlier published behavior. Implement this in the product namespace `statekind`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert support_size([0.5,0.5,0]) == 2
- assert support_size([0.01,0.99], tol=0.01) == 1

Errors and side effects:
Raise ValueError for invalid inputs described above; do not mutate input sequences.
