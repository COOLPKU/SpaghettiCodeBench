# Round 21: Apply a Choi matrix

Add `apply_choi(choi, operator, output_dim)` applying a Choi matrix by reshuffling to a superoperator with input dimension `len(operator)`. Applying the Choi matrix of the bit-flip unitary to `[[1, 0], [0, 0]]` returns `[[0, 0], [0, 1]]`.

Preserve all earlier published behavior. Implement this in the product namespace `channelkit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `apply_choi` returns the exact nested list asserted by the round test and rejects the documented invalid input with ValueError.

Errors and side effects:
- Malformed dimensions, shapes, or scalar ranges raise ValueError as stated in the requirement.
- Inputs are never mutated; returned matrices are fresh nested lists.
