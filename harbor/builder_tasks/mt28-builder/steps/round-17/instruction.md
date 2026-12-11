# Round 17: Global-phase equivalence

Add `phase_equivalent(a,b,tol=1e-12)`, true iff normalized vectors have same global phase up to Euclidean amplitude error tol; validate tol and both states.

Preserve all earlier published behavior. Implement this in the product namespace `statekind`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert phase_equivalent([1,0], [1j,0])
- assert not phase_equivalent([1,0], [0,1])

Errors and side effects:
Raise ValueError for invalid inputs described above; do not mutate input sequences.
