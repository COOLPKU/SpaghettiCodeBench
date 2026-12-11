# Round 39: Deterministic distribution report

Add `distribution_report(p,q)` returning a deterministic dictionary of overlap, root fidelity, total variation, Euclidean distance, both purities, and both Shannon entropies. Validate equal dimensions.

Preserve all earlier published behavior. Implement this in the product namespace `statekind`. Use only the Python standard library; do not import the original upstream product.

Examples:
- r=distribution_report([1,0],[0.5,0.5])
- assert list(r) == ["overlap","fidelity","total_variation","euclidean","purity_a","purity_b","entropy_a","entropy_b"]
- assert r["total_variation"] == 0.5 and r["entropy_b"] == 1

Errors and side effects:
Raise ValueError for invalid inputs described above; do not mutate input sequences.
