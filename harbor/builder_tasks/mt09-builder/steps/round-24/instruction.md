# Round 24: Sum repeated sample durations

Profile.total_duration sums all supplied durations, including repeated records.

Preserve all earlier published behavior. Implement this in the product namespace `stackprofile`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Profile.total_duration sums all supplied durations, including repeated records.

Errors and side effects:
Invalid inputs raise ValueError where specified; operations returning trees/profiles do not mutate their input.
