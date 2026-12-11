# Round 26: Computational measurement instrument

Add `computational_measurement(size)` returning a dictionary from outcome label to a one-element Kraus family holding that computational projector. The size-two instrument has labels 0 and 1, and outcome 1 applied to `[[1, 2], [3, 4]]` yields `[[0, 0], [0, 4]]`.

Preserve all earlier published behavior. Implement this in the product namespace `channelkit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `computational_measurement` returns the exact nested list asserted by the round test and rejects the documented invalid input with ValueError.

Errors and side effects:
- Malformed dimensions, shapes, or scalar ranges raise ValueError as stated in the requirement.
- Inputs are never mutated; returned matrices are fresh nested lists.
