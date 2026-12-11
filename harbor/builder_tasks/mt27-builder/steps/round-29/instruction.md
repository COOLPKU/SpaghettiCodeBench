# Round 29: Adjoint Kraus family

Add `adjoint_kraus(kraus)` returning the conjugate transposes in the same order after validating a common shape. `adjoint_kraus([[[1, 2j]]]) == [[[1], [-2j]]]`. An empty family raises `ValueError`.

Preserve all earlier published behavior. Implement this in the product namespace `channelkit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `adjoint_kraus` returns the exact nested list asserted by the round test and rejects the documented invalid input with ValueError.

Errors and side effects:
- Malformed dimensions, shapes, or scalar ranges raise ValueError as stated in the requirement.
- Inputs are never mutated; returned matrices are fresh nested lists.
