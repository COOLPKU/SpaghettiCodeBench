# Round 30: Trace non-increasing predicate

Add `is_trace_nonincreasing(kraus, tolerance=1e-10)` reporting whether the completeness operator is Hermitian with diagonal entries at most one within tolerance and vanishing off-diagonal entries. `[[[0.5]]]` qualifies and `[[[2]]]` does not.

Preserve all earlier published behavior. Implement this in the product namespace `channelkit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `is_trace_nonincreasing` returns the exact nested list asserted by the round test and rejects the documented invalid input with ValueError.

Errors and side effects:
- Malformed dimensions, shapes, or scalar ranges raise ValueError as stated in the requirement.
- Inputs are never mutated; returned matrices are fresh nested lists.
