# Round 36: Identity-channel superoperator

Add `identity_superoperator(size)` returning the `size^2`-by-`size^2` identity acting on row-major vectorized operators. `identity_superoperator(2) == identity_matrix(4)`, and applying it leaves every two-by-two operator unchanged.

Preserve all earlier published behavior. Implement this in the product namespace `channelkit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `identity_superoperator` returns the exact nested list asserted by the round test and rejects the documented invalid input with ValueError.

Errors and side effects:
- Malformed dimensions, shapes, or scalar ranges raise ValueError as stated in the requirement.
- Inputs are never mutated; returned matrices are fresh nested lists.
