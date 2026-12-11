# Round 35: Squared Frobenius norm

Add `frobenius_norm_squared(matrix)` summing squared absolute values of a nonempty rectangular matrix. `frobenius_norm_squared([[1, 1j], [2, 0]]) == 6`. An empty or ragged input raises `ValueError`.

Preserve all earlier published behavior. Implement this in the product namespace `channelkit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `frobenius_norm_squared` returns the exact nested list asserted by the round test and rejects the documented invalid input with ValueError.

Errors and side effects:
- Malformed dimensions, shapes, or scalar ranges raise ValueError as stated in the requirement.
- Inputs are never mutated; returned matrices are fresh nested lists.
