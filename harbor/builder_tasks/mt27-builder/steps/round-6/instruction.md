# Round 6: Matrix trace

Add `matrix_trace(matrix)` returning the sum of the diagonal of a nonempty square matrix. `matrix_trace([[1, 2], [3, 4]]) == 5`; a rectangular input raises `ValueError`.

Preserve all earlier published behavior. Implement this in the product namespace `channelkit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `matrix_trace` returns the exact nested list asserted by the round test and rejects the documented invalid input with ValueError.

Errors and side effects:
- Malformed dimensions, shapes, or scalar ranges raise ValueError as stated in the requirement.
- Inputs are never mutated; returned matrices are fresh nested lists.
