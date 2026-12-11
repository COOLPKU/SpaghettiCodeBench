# Round 22: Bit-flip channel

Add `bit_flip_channel(probability)` returning the two Kraus operators `sqrt(1-p) I` and `sqrt(p) X` for a real probability in `[0, 1]`. Applied to `[[1, 0], [0, 0]]` with `p = 0.25`, the output is `[[0.75, 0], [0, 0.25]]`. Probabilities outside the interval or booleans raise `ValueError`.

Preserve all earlier published behavior. Implement this in the product namespace `channelkit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `bit_flip_channel` returns the exact nested list asserted by the round test and rejects the documented invalid input with ValueError.

Errors and side effects:
- Malformed dimensions, shapes, or scalar ranges raise ValueError as stated in the requirement.
- Inputs are never mutated; returned matrices are fresh nested lists.
