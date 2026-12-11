# Round 19: Merge profile records

merge_profiles(left, right) returns a new profile with records concatenated in order; operands remain unchanged.

Preserve all earlier published behavior. Implement this in the product namespace `stackprofile`. Use only the Python standard library; do not import the original upstream product.

Examples:
- merge_profiles(left, right) returns a new profile with records concatenated in order; operands remain unchanged.

Errors and side effects:
Invalid inputs raise ValueError where specified; operations returning trees/profiles do not mutate their input.
