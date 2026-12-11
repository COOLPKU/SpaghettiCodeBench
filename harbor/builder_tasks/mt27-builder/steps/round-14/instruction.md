# Round 14: Kraus completeness operator

Add `kraus_completeness(kraus)` returning `sum_k K^dagger K` for a family with one input dimension. `kraus_completeness(dephasing_channel(2)) == [[1, 0], [0, 1]]`. An empty family or mismatched input dimensions raise `ValueError`.

Preserve all earlier published behavior. Implement this in the product namespace `channelkit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `kraus_completeness` returns the exact nested list asserted by the round test and rejects the documented invalid input with ValueError.

Errors and side effects:
- Malformed dimensions, shapes, or scalar ranges raise ValueError as stated in the requirement.
- Inputs are never mutated; returned matrices are fresh nested lists.
