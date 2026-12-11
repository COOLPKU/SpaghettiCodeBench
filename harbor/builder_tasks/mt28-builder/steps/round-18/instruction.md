# Round 18: Validate diagonal states

Add `validate_diagonal_state(diagonal)` as a direct alias-by-value contract: return a fresh valid probability list representing a diagonal density operator.

Preserve all earlier published behavior. Implement this in the product namespace `statekind`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert validate_diagonal_state([0.2,0.8]) == [0.2,0.8]
- with pytest.raises(ValueError): validate_diagonal_state([0.2,0.3])

Errors and side effects:
Raise ValueError for invalid inputs described above; do not mutate input sequences.
