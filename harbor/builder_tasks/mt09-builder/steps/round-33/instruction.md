# Round 33: Query profile inclusive cost

profile_inclusive_time(profile, name) returns the frame's inclusive cost, or zero when absent.

Preserve all earlier published behavior. Implement this in the product namespace `stackprofile`. Use only the Python standard library; do not import the original upstream product.

Examples:
- profile_inclusive_time(profile, name) returns the frame's inclusive cost, or zero when absent.

Errors and side effects:
Invalid inputs raise ValueError where specified; operations returning trees/profiles do not mutate their input.
