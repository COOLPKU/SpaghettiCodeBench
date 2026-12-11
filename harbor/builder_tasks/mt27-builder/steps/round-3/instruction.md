# Round 3: Diagonal matrix construction

Add `diagonal_matrix(values)`. Build the square matrix whose diagonal equals the given sequence, keeping entry types. `diagonal_matrix([2, 3]) == [[2, 0], [0, 3]]`. An empty sequence raises `ValueError`.

Preserve all earlier published behavior. Implement this in the product namespace `channelkit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `diagonal_matrix` returns the exact nested list asserted by the round test and rejects the documented invalid input with ValueError.

Errors and side effects:
- Malformed dimensions, shapes, or scalar ranges raise ValueError as stated in the requirement.
- Inputs are never mutated; returned matrices are fresh nested lists.
