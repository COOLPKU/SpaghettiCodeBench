# Round 15: Pure-state fidelity

Add `pure_fidelity(a,b)` as the squared pure-state overlap; valid equal dimensions are required.

Preserve all earlier published behavior. Implement this in the product namespace `statekind`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert pure_fidelity([1,0], [0,1]) == 0
- assert math.isclose(pure_fidelity([1,0], [1/math.sqrt(2),1/math.sqrt(2)]), 0.5)

Errors and side effects:
Raise ValueError for invalid inputs described above; do not mutate input sequences.
