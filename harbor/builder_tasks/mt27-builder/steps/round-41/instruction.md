# Round 41: Discrete channel power

Add `channel_power(kraus, exponent)` composing a channel with itself `exponent` times for a non-negative non-boolean integer, with exponent zero returning the identity family `[[identity_matrix(input_dim)]]`. The bit-flip unitary squared is the identity, so `channel_power([[ [0, 1], [1, 0] ]], 2)` maps `[[1, 0], [0, 0]]` back to itself. A negative or non-integer exponent raises `ValueError`.

Preserve all earlier published behavior. Implement this in the product namespace `channelkit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `channel_power` returns the exact nested list asserted by the round test and rejects the documented invalid input with ValueError.

Errors and side effects:
- Malformed dimensions, shapes, or scalar ranges raise ValueError as stated in the requirement.
- Inputs are never mutated; returned matrices are fresh nested lists.
