# Round 32: Query profile frame hits

profile_hits(profile, name) returns the frame hit count, or zero when absent.

Preserve all earlier published behavior. Implement this in the product namespace `stackprofile`. Use only the Python standard library; do not import the original upstream product.

Examples:
- profile_hits(profile, name) returns the frame hit count, or zero when absent.

Errors and side effects:
Invalid inputs raise ValueError where specified; operations returning trees/profiles do not mutate their input.
