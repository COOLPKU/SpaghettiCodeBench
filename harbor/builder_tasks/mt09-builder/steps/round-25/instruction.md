# Round 25: Represent empty profile trees

An empty profile has an empty-record root tree, zero totals, and only reports the root when zero-cost rows are requested.

Preserve all earlier published behavior. Implement this in the product namespace `stackprofile`. Use only the Python standard library; do not import the original upstream product.

Examples:
- An empty profile has an empty-record root tree, zero totals, and only reports the root when zero-cost rows are requested.

Errors and side effects:
Invalid inputs raise ValueError where specified; operations returning trees/profiles do not mutate their input.
