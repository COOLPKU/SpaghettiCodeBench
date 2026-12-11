# Round 39: Validate a probability scalar

Add `validate_probability(value)` returning a float for a finite real number in `[0, 1]`. `validate_probability(0.25) == 0.25` and `validate_probability(1) == 1.0`; booleans, complex numbers, infinities, and out-of-range values raise `ValueError`.

Preserve all earlier published behavior. Implement this in the product namespace `channelkit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `validate_probability` returns the exact nested list asserted by the round test and rejects the documented invalid input with ValueError.

Errors and side effects:
- Malformed dimensions, shapes, or scalar ranges raise ValueError as stated in the requirement.
- Inputs are never mutated; returned matrices are fresh nested lists.
