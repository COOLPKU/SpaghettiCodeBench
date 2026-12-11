# Round 2: Normalize nonzero weights

Add `normalize_weights(weights)`: accept a nonempty finite nonnegative real sequence with positive sum and return a new list divided by its sum. Input need not already sum to one.

Preserve all earlier published behavior. Implement this in the product namespace `statekind`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert normalize_weights([2, 6]) == [0.25, 0.75]
- with pytest.raises(ValueError): normalize_weights([0, 0])

Errors and side effects:
Raise ValueError for invalid inputs described above; do not mutate input sequences.
