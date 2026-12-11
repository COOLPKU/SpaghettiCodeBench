# Round 35: Merge empty profile sequences

merge_profile_sequence(profiles) handles an empty sequence by returning an empty Profile.

Preserve all earlier published behavior. Implement this in the product namespace `stackprofile`. Use only the Python standard library; do not import the original upstream product.

Examples:
- merge_profile_sequence(profiles) handles an empty sequence by returning an empty Profile.

Errors and side effects:
Invalid inputs raise ValueError where specified; operations returning trees/profiles do not mutate their input.
