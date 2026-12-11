# Round 2: Reject malformed stack records

Both aggregators reject empty stacks, non-string or empty frame names, and malformed records with ValueError; weighted durations must be finite, nonnegative numbers and not booleans.

Preserve all earlier published behavior. Implement this in the product namespace `stackprofile`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Both aggregators reject empty stacks, non-string or empty frame names, and malformed records with ValueError; weighted durations must be finite, nonnegative numbers and not booleans.

Errors and side effects:
Invalid inputs raise ValueError where specified; operations returning trees/profiles do not mutate their input.
