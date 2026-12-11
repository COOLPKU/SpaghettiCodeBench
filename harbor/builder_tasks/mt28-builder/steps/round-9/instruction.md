# Round 9: Rényi entropy

Add `renyi_entropy(p, alpha)` in bits for finite positive real alpha; when alpha differs from one by less than 1e-8, return Shannon entropy.

Preserve all earlier published behavior. Implement this in the product namespace `statekind`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert renyi_entropy([0.5,0.5], 2) == 1
- assert renyi_entropy([0.25,0.75], 1) == shannon_entropy([0.25,0.75])
- with pytest.raises(ValueError): renyi_entropy([1], 0)

Errors and side effects:
Raise ValueError for invalid inputs described above; do not mutate input sequences.
