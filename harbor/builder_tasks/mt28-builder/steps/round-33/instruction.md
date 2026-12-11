# Round 33: Permutation channel

Add `permutation_stochastic(permutation)` returning the column-stochastic matrix mapping input coordinate j to output coordinate permutation[j]; require a permutation of 0..n-1.

Preserve all earlier published behavior. Implement this in the product namespace `statekind`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert permutation_stochastic([1,0]) == [[0.0,1.0],[1.0,0.0]]
- with pytest.raises(ValueError): permutation_stochastic([0,0])

Errors and side effects:
Raise ValueError for invalid inputs described above; do not mutate input sequences.
