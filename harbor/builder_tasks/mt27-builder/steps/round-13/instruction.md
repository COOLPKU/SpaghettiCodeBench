# Round 13: Uniform depolarizing channel

Add `depolarizing_channel(size)` returning the `size*size` matrix units `E_ij / sqrt(size)` in row-major order. The family maps every state to `trace(state) * I / size`, so `[[1, 0], [0, 0]]` maps to `[[0.5, 0], [0, 0.5]]` for size two.

Preserve all earlier published behavior. Implement this in the product namespace `channelkit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `depolarizing_channel` returns the exact nested list asserted by the round test and rejects the documented invalid input with ValueError.

Errors and side effects:
- Malformed dimensions, shapes, or scalar ranges raise ValueError as stated in the requirement.
- Inputs are never mutated; returned matrices are fresh nested lists.
