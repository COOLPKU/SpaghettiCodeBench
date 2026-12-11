# Round 25: Amplitude-damping channel

Add `amplitude_damping_channel(probability)` returning `[[1, 0], [0, sqrt(1-p)]]` and `[[0, sqrt(p)], [0, 0]]`. For `p = 0.36` applied to the excited state `[[0, 0], [0, 1]]`, the output diagonal is `(0.36, 0.64)`.

Preserve all earlier published behavior. Implement this in the product namespace `channelkit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `amplitude_damping_channel` returns the exact nested list asserted by the round test and rejects the documented invalid input with ValueError.

Errors and side effects:
- Malformed dimensions, shapes, or scalar ranges raise ValueError as stated in the requirement.
- Inputs are never mutated; returned matrices are fresh nested lists.
