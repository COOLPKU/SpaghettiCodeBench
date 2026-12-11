# Round 38: Validate a channel shape

Add `validate_channel(kraus, input_dim=None, output_dim=None, tolerance=1e-10)` checking an optional declared input and output dimension and requiring trace preservation, then returning the observed `(input_dim, output_dim)`. `validate_channel(dephasing_channel(2), 2, 2) == (2, 2)`; a declared output of three for the amplitude-damping family raises `ValueError`.

Preserve all earlier published behavior. Implement this in the product namespace `channelkit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `validate_channel` returns the exact nested list asserted by the round test and rejects the documented invalid input with ValueError.

Errors and side effects:
- Malformed dimensions, shapes, or scalar ranges raise ValueError as stated in the requirement.
- Inputs are never mutated; returned matrices are fresh nested lists.
