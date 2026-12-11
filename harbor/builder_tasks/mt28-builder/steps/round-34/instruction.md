# Round 34: Mix probability distributions

Add `mix_distributions(distributions,weights)` as the weighted convex combination; require nonempty equally sized valid distributions and valid normalized weights.

Preserve all earlier published behavior. Implement this in the product namespace `statekind`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert mix_distributions([[1,0],[0,1]],[0.25,0.75]) == [0.25,0.75]
- with pytest.raises(ValueError): mix_distributions([[1,0]],[0.5])

Errors and side effects:
Raise ValueError for invalid inputs described above; do not mutate input sequences.
