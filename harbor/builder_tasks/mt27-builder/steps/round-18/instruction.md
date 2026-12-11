# Round 18: Choi reshuffle to superoperator

Add `choi_to_superoperator(choi, input_dim, output_dim)` reshuffling into the row-major superoperator `S[(a, b)][(i, j)] = J[(a, i)][(b, j)]`. Reshuffling the identity channel Choi on two dimensions returns `identity_matrix(4)`. A Choi size differing from `input_dim * output_dim` raises `ValueError`.

Preserve all earlier published behavior. Implement this in the product namespace `channelkit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `choi_to_superoperator` returns the exact nested list asserted by the round test and rejects the documented invalid input with ValueError.

Errors and side effects:
- Malformed dimensions, shapes, or scalar ranges raise ValueError as stated in the requirement.
- Inputs are never mutated; returned matrices are fresh nested lists.
