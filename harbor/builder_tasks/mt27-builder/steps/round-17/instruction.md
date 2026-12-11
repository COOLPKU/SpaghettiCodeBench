# Round 17: Kraus-to-Choi representation

Add `kraus_to_choi(kraus)` returning the unnormalized Choi matrix `sum_k vec(K_k) vec(K_k)^dagger`, where `vec` stacks rows of the operator and the Choi basis order is output index then input index. For the identity channel on two dimensions, entries `(0, 0)`, `(0, 3)`, `(3, 0)`, and `(3, 3)` equal one.

Preserve all earlier published behavior. Implement this in the product namespace `channelkit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `kraus_to_choi` returns the exact nested list asserted by the round test and rejects the documented invalid input with ValueError.

Errors and side effects:
- Malformed dimensions, shapes, or scalar ranges raise ValueError as stated in the requirement.
- Inputs are never mutated; returned matrices are fresh nested lists.
