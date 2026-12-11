# Round 8: Computational matrix units

Add `basis_matrix(rows, columns, row, column)`. Return the `rows`-by-`columns` matrix with a single one at the requested position. `basis_matrix(2, 3, 1, 2) == [[0, 0, 0], [0, 0, 1]]`; an out-of-range index raises `ValueError`.

Preserve all earlier published behavior. Implement this in the product namespace `channelkit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `basis_matrix` returns the exact nested list asserted by the round test and rejects the documented invalid input with ValueError.

Errors and side effects:
- Malformed dimensions, shapes, or scalar ranges raise ValueError as stated in the requirement.
- Inputs are never mutated; returned matrices are fresh nested lists.
