# Round 1: Validate probability vectors

Add `validate_distribution(values)` returning a fresh list of finite, nonnegative real probabilities whose sum is one (absolute tolerance 1e-12). Reject empty input, booleans, complex numbers, strings, NaN and infinity with ValueError.

Preserve all earlier published behavior. Implement this in the product namespace `statekind`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert validate_distribution([0.25, 0.75]) == [0.25, 0.75]
- assert validate_distribution((1,)) == [1.0]
- with pytest.raises(ValueError): validate_distribution([0.2, 0.2])

Errors and side effects:
Raise ValueError for invalid inputs described above; do not mutate input sequences.
