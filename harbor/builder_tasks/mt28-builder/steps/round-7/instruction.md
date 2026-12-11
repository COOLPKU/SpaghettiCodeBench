# Round 7: Distribution purity

Add `purity(p)` returning sum(p_i squared) for a valid probability vector.

Preserve all earlier published behavior. Implement this in the product namespace `statekind`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert purity([0.5,0.5]) == 0.5
- assert purity([1,0,0]) == 1

Errors and side effects:
Raise ValueError for invalid inputs described above; do not mutate input sequences.
