# Round 24: Depolarizing channel with probability

Add `depolarizing_probability_channel(probability)` returning `sqrt(1-p) I`, `sqrt(p/3) X`, `sqrt(p/3) Y`, and `sqrt(p/3) Z`. For `p = 0.75` applied to `[[1, 0], [0, 0]]`, both diagonal entries are `0.5`. Probabilities outside `[0, 1]` raise `ValueError`.

Preserve all earlier published behavior. Implement this in the product namespace `channelkit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `depolarizing_probability_channel` returns the exact nested list asserted by the round test and rejects the documented invalid input with ValueError.

Errors and side effects:
- Malformed dimensions, shapes, or scalar ranges raise ValueError as stated in the requirement.
- Inputs are never mutated; returned matrices are fresh nested lists.
