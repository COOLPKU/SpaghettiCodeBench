# Round 23: Phase-flip channel

Add `phase_flip_channel(probability)` returning `sqrt(1-p) I` and `sqrt(p) Z`. Applied to `[[0, 1], [1, 0]]` with `p = 0.25`, the output is `[[0, 0.5], [0.5, 0]]`. The same probability validation as the bit-flip channel applies.

Preserve all earlier published behavior. Implement this in the product namespace `channelkit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `phase_flip_channel` returns the exact nested list asserted by the round test and rejects the documented invalid input with ValueError.

Errors and side effects:
- Malformed dimensions, shapes, or scalar ranges raise ValueError as stated in the requirement.
- Inputs are never mutated; returned matrices are fresh nested lists.
