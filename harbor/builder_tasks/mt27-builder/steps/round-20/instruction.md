# Round 20: Apply a superoperator

Add `apply_superoperator(superoperator, operator, output_dim)` applying `S` to a square operator treated as a row-major vector. With the diagonal superoperator that fixes entries `(0, 0)` and `(3, 3)`, the input `[[2, 0], [0, 3]]` returns `[[2, 0], [0, 3]]`. Incompatible square sizes raise `ValueError`.

Preserve all earlier published behavior. Implement this in the product namespace `channelkit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `apply_superoperator` returns the exact nested list asserted by the round test and rejects the documented invalid input with ValueError.

Errors and side effects:
- Malformed dimensions, shapes, or scalar ranges raise ValueError as stated in the requirement.
- Inputs are never mutated; returned matrices are fresh nested lists.
