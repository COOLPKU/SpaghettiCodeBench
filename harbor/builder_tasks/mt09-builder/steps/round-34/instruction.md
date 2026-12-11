# Round 34: Query profile self cost

profile_self_time(profile, name) returns the frame's self cost, or zero when absent.

Preserve all earlier published behavior. Implement this in the product namespace `stackprofile`. Use only the Python standard library; do not import the original upstream product.

Examples:
- profile_self_time(profile, name) returns the frame's self cost, or zero when absent.

Errors and side effects:
Invalid inputs raise ValueError where specified; operations returning trees/profiles do not mutate their input.
