# Round 12: Computational-basis dephasing

Add `dephasing_channel(size)` returning the `size` computational projectors `|i><i|` as a Kraus family. Applying it to `[[1, 2j], [3, 4]]` yields `[[1, 0], [0, 4]]`, and the completeness of the family is the identity.

Preserve all earlier published behavior. Implement this in the product namespace `channelkit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `dephasing_channel` returns the exact nested list asserted by the round test and rejects the documented invalid input with ValueError.

Errors and side effects:
- Malformed dimensions, shapes, or scalar ranges raise ValueError as stated in the requirement.
- Inputs are never mutated; returned matrices are fresh nested lists.
