# Round 33: Normalize a matrix by its trace

Add `normalize_state_trace(matrix)` dividing every entry by the matrix trace. `normalize_state_trace([[2, 0], [0, 2]]) == [[0.5, 0], [0, 0.5]]`; zero trace raises `ValueError`.

Preserve all earlier published behavior. Implement this in the product namespace `channelkit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `normalize_state_trace` returns the exact nested list asserted by the round test and rejects the documented invalid input with ValueError.

Errors and side effects:
- Malformed dimensions, shapes, or scalar ranges raise ValueError as stated in the requirement.
- Inputs are never mutated; returned matrices are fresh nested lists.
