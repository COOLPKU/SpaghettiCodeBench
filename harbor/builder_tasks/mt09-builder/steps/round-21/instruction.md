# Round 21: Filter by maximum duration

Profile.filtered accepts an inclusive max_duration and rejects a maximum below the minimum.

Preserve all earlier published behavior. Implement this in the product namespace `stackprofile`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Profile.filtered accepts an inclusive max_duration and rejects a maximum below the minimum.

Errors and side effects:
Invalid inputs raise ValueError where specified; operations returning trees/profiles do not mutate their input.
