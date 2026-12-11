# Round 7: Dense matrix multiplication

Add `matrix_multiply(left, right)` for compatible nonempty rectangular matrices, summing over the shared inner dimension. `matrix_multiply([[1, 2], [3, 4]], [[2], [1]]) == [[4], [10]]`. Incompatible inner dimensions raise `ValueError`.

Preserve all earlier published behavior. Implement this in the product namespace `channelkit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `matrix_multiply` returns the exact nested list asserted by the round test and rejects the documented invalid input with ValueError.

Errors and side effects:
- Malformed dimensions, shapes, or scalar ranges raise ValueError as stated in the requirement.
- Inputs are never mutated; returned matrices are fresh nested lists.
