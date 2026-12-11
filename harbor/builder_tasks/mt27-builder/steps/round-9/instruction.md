# Round 9: Apply a Kraus family

Add `apply_kraus(operator, kraus)` computing `sum_k K operator K^dagger` for a nonempty family of common-shape operators. Applied to the state `[[1, 0], [0, 0]]`, the family `[[[0, 1], [1, 0]]]` yields `[[0, 0], [0, 1]]`. An empty family raises `ValueError`.

Preserve all earlier published behavior. Implement this in the product namespace `channelkit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `apply_kraus` returns the exact nested list asserted by the round test and rejects the documented invalid input with ValueError.

Errors and side effects:
- Malformed dimensions, shapes, or scalar ranges raise ValueError as stated in the requirement.
- Inputs are never mutated; returned matrices are fresh nested lists.
