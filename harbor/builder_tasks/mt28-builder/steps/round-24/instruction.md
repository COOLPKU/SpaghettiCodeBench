# Round 24: Diagonal-state entropy

Add `diagonal_entropy(diagonal)` in bits with zero terms omitted.

Preserve all earlier published behavior. Implement this in the product namespace `statekind`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert diagonal_entropy([0.5,0.5]) == 1
- assert diagonal_entropy([1,0]) == 0

Errors and side effects:
Raise ValueError for invalid inputs described above; do not mutate input sequences.
