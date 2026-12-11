# Round 28: Tensor product of Kraus maps

Add `tensor_kraus(first, second)` returning the Kronecker products of the two families with first-then-second subsystem ordering. The tensor of the identity family with the bit-flip family yields the four-by-four swap matrix and maps `|00><00|` to `|01><01|`.

Preserve all earlier published behavior. Implement this in the product namespace `channelkit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `tensor_kraus` returns the exact nested list asserted by the round test and rejects the documented invalid input with ValueError.

Errors and side effects:
- Malformed dimensions, shapes, or scalar ranges raise ValueError as stated in the requirement.
- Inputs are never mutated; returned matrices are fresh nested lists.
