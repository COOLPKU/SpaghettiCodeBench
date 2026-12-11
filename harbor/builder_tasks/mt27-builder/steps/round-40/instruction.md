# Round 40: Choi matrix trace

Add `choi_trace(choi)` returning the sum of the Choi diagonal. For a trace-preserving map this equals the input dimension, so the identity channel on two dimensions has Choi trace two and the size-three dephasing family has Choi trace three. A non-square input raises `ValueError`.

Preserve all earlier published behavior. Implement this in the product namespace `channelkit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `choi_trace` returns the exact nested list asserted by the round test and rejects the documented invalid input with ValueError.

Errors and side effects:
- Malformed dimensions, shapes, or scalar ranges raise ValueError as stated in the requirement.
- Inputs are never mutated; returned matrices are fresh nested lists.
