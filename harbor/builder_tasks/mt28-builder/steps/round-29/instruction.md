# Round 29: Validate a column-stochastic channel

Add `validate_stochastic(matrix)` for a nonempty rectangular row-major matrix of finite nonnegative real entries whose each column sums to one; return fresh rows.

Preserve all earlier published behavior. Implement this in the product namespace `statekind`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert validate_stochastic([[1,0],[0,1]]) == [[1.0,0.0],[0.0,1.0]]
- assert validate_stochastic([[0.2],[0.8]]) == [[0.2],[0.8]]
- with pytest.raises(ValueError): validate_stochastic([[0.5,0.5]])

Errors and side effects:
Raise ValueError for invalid inputs described above; do not mutate input sequences.
