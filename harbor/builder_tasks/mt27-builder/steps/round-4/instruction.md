# Round 4: Complex adjoint

Add `adjoint(matrix)`. Return the conjugate transpose of a nonempty rectangular matrix. `adjoint([[1+2j, 3]]) == [[1-2j], [3]]`; a ragged or empty input raises `ValueError`.

Preserve all earlier published behavior. Implement this in the product namespace `channelkit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `adjoint` returns the exact nested list asserted by the round test and rejects the documented invalid input with ValueError.

Errors and side effects:
- Malformed dimensions, shapes, or scalar ranges raise ValueError as stated in the requirement.
- Inputs are never mutated; returned matrices are fresh nested lists.
