# Round 12: Min-entropy

Add `min_entropy(p)` in bits, defined as minus log2 of the maximum probability.

Preserve all earlier published behavior. Implement this in the product namespace `statekind`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert min_entropy([0.5,0.5]) == 1
- assert min_entropy([1,0]) == 0

Errors and side effects:
Raise ValueError for invalid inputs described above; do not mutate input sequences.
