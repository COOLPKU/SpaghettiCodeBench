# Round 11: Unitary channel constructor

Add `unitary_channel(unitary)` returning a one-element Kraus family `[unitary]` after validating that the input is finite, square, and satisfies `U^dagger U = I` within `1e-10`. The returned operator must not alias the argument. `unitary_channel([[0, 1], [1, 0]]) == [[[0, 1], [1, 0]]]`; a non-unitary square matrix raises `ValueError`.

Preserve all earlier published behavior. Implement this in the product namespace `channelkit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `unitary_channel` returns the exact nested list asserted by the round test and rejects the documented invalid input with ValueError.

Errors and side effects:
- Malformed dimensions, shapes, or scalar ranges raise ValueError as stated in the requirement.
- Inputs are never mutated; returned matrices are fresh nested lists.
