# Round 19: Superoperator reshuffle to Choi

Add `superoperator_to_choi(superoperator, input_dim, output_dim)` as the inverse reshuffle: `J[(a, i)][(b, j)] = S[(a, b)][(i, j)]`. Round-tripping any Choi matrix through both reshuffles is lossless. A superoperator with `output_dim^2` rows and `input_dim^2` columns is required.

Preserve all earlier published behavior. Implement this in the product namespace `channelkit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `superoperator_to_choi` returns the exact nested list asserted by the round test and rejects the documented invalid input with ValueError.

Errors and side effects:
- Malformed dimensions, shapes, or scalar ranges raise ValueError as stated in the requirement.
- Inputs are never mutated; returned matrices are fresh nested lists.
