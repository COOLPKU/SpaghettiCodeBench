# Round 37: Channel action on matrix units

Add `action_on_basis(kraus, input_dim)` returning the square list of images of every matrix unit, indexed by row then column. For the bit-flip unitary family and dimension two, the image of `|0><0|` is `[[0, 0], [0, 1]]` and of `|0><1|` is `[[0, 0], [1, 0]]`. A family whose input dimension differs raises `ValueError`.

Preserve all earlier published behavior. Implement this in the product namespace `channelkit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `action_on_basis` returns the exact nested list asserted by the round test and rejects the documented invalid input with ValueError.

Errors and side effects:
- Malformed dimensions, shapes, or scalar ranges raise ValueError as stated in the requirement.
- Inputs are never mutated; returned matrices are fresh nested lists.
