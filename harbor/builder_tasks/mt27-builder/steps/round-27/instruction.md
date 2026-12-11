# Round 27: Sequential Kraus composition

Add `compose_kraus(after, before)` returning the family of pairwise products `A @ B` describing `after(before(X))`. Both families must have matching intermediate dimensions or `ValueError` is raised. Composing the bit-flip unitary with the identity family yields the same map, so `[[1, 0], [0, 0]]` maps to `[[0, 0], [0, 1]]`.

Preserve all earlier published behavior. Implement this in the product namespace `channelkit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `compose_kraus` returns the exact nested list asserted by the round test and rejects the documented invalid input with ValueError.

Errors and side effects:
- Malformed dimensions, shapes, or scalar ranges raise ValueError as stated in the requirement.
- Inputs are never mutated; returned matrices are fresh nested lists.
