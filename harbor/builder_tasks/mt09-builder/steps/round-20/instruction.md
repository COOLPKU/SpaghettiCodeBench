# Round 20: Filter by minimum duration

Profile.filtered(min_duration=...) includes records at the threshold and rejects invalid thresholds.

Preserve all earlier published behavior. Implement this in the product namespace `stackprofile`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Profile.filtered(min_duration=...) includes records at the threshold and rejects invalid thresholds.

Errors and side effects:
Invalid inputs raise ValueError where specified; operations returning trees/profiles do not mutate their input.
