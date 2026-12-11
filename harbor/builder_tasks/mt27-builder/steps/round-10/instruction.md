# Round 10: Kraus dimension consistency

Add `kraus_dimensions(kraus)` returning `(input_dim, output_dim)` as `(columns, rows)` of the common Kraus shape. `kraus_dimensions([[[1, 0]], [[0, 1]]]) == (2, 1)`. Empty families, ragged operators, and mixed shapes raise `ValueError`.

Preserve all earlier published behavior. Implement this in the product namespace `channelkit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `kraus_dimensions` returns the exact nested list asserted by the round test and rejects the documented invalid input with ValueError.

Errors and side effects:
- Malformed dimensions, shapes, or scalar ranges raise ValueError as stated in the requirement.
- Inputs are never mutated; returned matrices are fresh nested lists.
