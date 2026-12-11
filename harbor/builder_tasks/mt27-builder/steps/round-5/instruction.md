# Round 5: Kronecker tensor product

Add `tensor_product(left, right)` using left-then-right subsystem ordering. `tensor_product([[1, 2]], [[3], [4]]) == [[3, 6], [4, 8]]`. Empty or ragged operands raise `ValueError`.

Preserve all earlier published behavior. Implement this in the product namespace `channelkit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `tensor_product` returns the exact nested list asserted by the round test and rejects the documented invalid input with ValueError.

Errors and side effects:
- Malformed dimensions, shapes, or scalar ranges raise ValueError as stated in the requirement.
- Inputs are never mutated; returned matrices are fresh nested lists.
