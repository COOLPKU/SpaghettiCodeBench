# Round 40: Count distinct profile stacks

profile_distinct_stacks(profile) returns the number of distinct stack tuples.

Preserve all earlier published behavior. Implement this in the product namespace `stackprofile`. Use only the Python standard library; do not import the original upstream product.

Examples:
- profile_distinct_stacks(profile) returns the number of distinct stack tuples.

Errors and side effects:
Invalid inputs raise ValueError where specified; operations returning trees/profiles do not mutate their input.
