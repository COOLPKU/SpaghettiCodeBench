# Round 15: Trace-preserving predicate

Add `is_trace_preserving(kraus, tolerance=1e-10)` reporting whether the completeness operator equals the identity within the tolerance. `is_trace_preserving(dephasing_channel(2))` is `True`, while `is_trace_preserving([[[1, 0], [0, 0]]])` is `False`.

Preserve all earlier published behavior. Implement this in the product namespace `channelkit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `is_trace_preserving` returns the exact nested list asserted by the round test and rejects the documented invalid input with ValueError.

Errors and side effects:
- Malformed dimensions, shapes, or scalar ranges raise ValueError as stated in the requirement.
- Inputs are never mutated; returned matrices are fresh nested lists.
