# Round 31: Unital channel predicate

Add `is_unital(kraus, tolerance=1e-10)` reporting whether `sum_k K K^dagger` equals the identity on the output space. The dephasing family is unital, while the amplitude-damping family with `p = 0.5` is not. An empty family raises `ValueError`.

Preserve all earlier published behavior. Implement this in the product namespace `channelkit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `is_unital` returns the exact nested list asserted by the round test and rejects the documented invalid input with ValueError.

Errors and side effects:
- Malformed dimensions, shapes, or scalar ranges raise ValueError as stated in the requirement.
- Inputs are never mutated; returned matrices are fresh nested lists.
