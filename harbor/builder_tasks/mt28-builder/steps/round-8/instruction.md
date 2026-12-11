# Round 8: Shannon entropy

Add `shannon_entropy(p)` in bits; terms with zero probability contribute zero.

Preserve all earlier published behavior. Implement this in the product namespace `statekind`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert shannon_entropy([0.5,0.5]) == 1
- assert shannon_entropy([1,0]) == 0

Errors and side effects:
Raise ValueError for invalid inputs described above; do not mutate input sequences.
