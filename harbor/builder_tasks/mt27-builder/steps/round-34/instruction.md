# Round 34: Partial trace over the second factor

Add `partial_trace_second(matrix, first_dim, second_dim)` tracing out the second tensor factor of a square matrix of size `first_dim * second_dim`. For the two-by-two factorization of `[[1, 0, 0, 0], [0, 2, 3, 0], [0, 4, 5, 0], [0, 0, 0, 6]]` the result is `[[3, 0], [0, 11]]`; a size mismatch raises `ValueError`.

Preserve all earlier published behavior. Implement this in the product namespace `channelkit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `partial_trace_second` returns the exact nested list asserted by the round test and rejects the documented invalid input with ValueError.

Errors and side effects:
- Malformed dimensions, shapes, or scalar ranges raise ValueError as stated in the requirement.
- Inputs are never mutated; returned matrices are fresh nested lists.
