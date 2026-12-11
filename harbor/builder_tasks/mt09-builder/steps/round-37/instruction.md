# Round 37: Filter profiles by frame

filter_profile_frame(profile, name) returns a Profile containing only stacks with that frame.

Preserve all earlier published behavior. Implement this in the product namespace `stackprofile`. Use only the Python standard library; do not import the original upstream product.

Examples:
- filter_profile_frame(profile, name) returns a Profile containing only stacks with that frame.

Errors and side effects:
Invalid inputs raise ValueError where specified; operations returning trees/profiles do not mutate their input.
