# Round 2: Square identity matrices

Add `identity_matrix(size)`. Return the `size`-by-`size` nested list with ones on the diagonal and zeros elsewhere. `identity_matrix(2) == [[1, 0], [0, 1]]`; size zero raises `ValueError`.

Preserve all earlier published behavior. Implement this in the product namespace `channelkit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `identity_matrix` returns the exact nested list asserted by the round test and rejects the documented invalid input with ValueError.

Errors and side effects:
- Malformed dimensions, shapes, or scalar ranges raise ValueError as stated in the requirement.
- Inputs are never mutated; returned matrices are fresh nested lists.
