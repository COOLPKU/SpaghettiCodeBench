# Round 32: Identity channel constructor

Add `identity_stochastic(size)` returning an integer-sized square identity matrix; reject booleans, nonintegers, and sizes below one.

Preserve all earlier published behavior. Implement this in the product namespace `statekind`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert identity_stochastic(2) == [[1.0,0.0],[0.0,1.0]]
- with pytest.raises(ValueError): identity_stochastic(0)
- with pytest.raises(ValueError): identity_stochastic(True)

Errors and side effects:
Raise ValueError for invalid inputs described above; do not mutate input sequences.
