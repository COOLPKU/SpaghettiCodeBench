# Round 32: Maximally mixed state

Add `maximally_mixed_state(size)` returning `I / size`. `maximally_mixed_state(2) == [[0.5, 0], [0, 0.5]]`, and its trace is one for every positive size.

Preserve all earlier published behavior. Implement this in the product namespace `channelkit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `maximally_mixed_state` returns the exact nested list asserted by the round test and rejects the documented invalid input with ValueError.

Errors and side effects:
- Malformed dimensions, shapes, or scalar ranges raise ValueError as stated in the requirement.
- Inputs are never mutated; returned matrices are fresh nested lists.
