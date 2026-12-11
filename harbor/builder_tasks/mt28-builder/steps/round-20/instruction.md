# Round 20: Diagonal-state root fidelity

Add `diagonal_fidelity(a,b)` returning the root fidelity sum(sqrt(a_i*b_i)) for diagonal states.

Preserve all earlier published behavior. Implement this in the product namespace `statekind`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert diagonal_fidelity([1,0],[0.25,0.75]) == 0.5
- assert diagonal_fidelity([0.2,0.8],[0.2,0.8]) == 1

Errors and side effects:
Raise ValueError for invalid inputs described above; do not mutate input sequences.
