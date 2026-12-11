# Round 1: Positive matrix dimensions

Add `matrix_dimension(value)`. Return `value` unchanged as an `int` when it is a genuine integer of at least one. Booleans, floats, and non-integers are rejected: `matrix_dimension(3) == 3`, while `matrix_dimension(True)` raises `ValueError`.

Preserve all earlier published behavior. Implement this in the product namespace `channelkit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `matrix_dimension` returns the exact nested list asserted by the round test and rejects the documented invalid input with ValueError.

Errors and side effects:
- Malformed dimensions, shapes, or scalar ranges raise ValueError as stated in the requirement.
- Inputs are never mutated; returned matrices are fresh nested lists.
