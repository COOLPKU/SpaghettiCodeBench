# Round 25: Diagonal Rényi entropy

Add `diagonal_renyi_entropy(diagonal,alpha)` in bits using the same alpha rules and alpha-near-one continuity as `renyi_entropy`.

Preserve all earlier published behavior. Implement this in the product namespace `statekind`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert diagonal_renyi_entropy([0.5,0.5],2) == 1
- assert diagonal_renyi_entropy([0.25,0.75],1) == diagonal_entropy([0.25,0.75])

Errors and side effects:
Raise ValueError for invalid inputs described above; do not mutate input sequences.
