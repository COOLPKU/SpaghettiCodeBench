# Round 4: Classical root fidelity

Add `classical_fidelity(p, q)` returning sum(sqrt(p_i*q_i)); require valid equal-length probability vectors.

Preserve all earlier published behavior. Implement this in the product namespace `statekind`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert math.isclose(classical_fidelity([1,0], [0.25,0.75]), 0.5)
- assert classical_fidelity([0.2,0.8], [0.2,0.8]) == 1.0

Errors and side effects:
Raise ValueError for invalid inputs described above; do not mutate input sequences.
