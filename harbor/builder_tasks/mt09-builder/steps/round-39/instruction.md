# Round 39: Count profile samples

profile_sample_count(profile) returns the number of stored sample records.

Preserve all earlier published behavior. Implement this in the product namespace `stackprofile`. Use only the Python standard library; do not import the original upstream product.

Examples:
- profile_sample_count(profile) returns the number of stored sample records.

Errors and side effects:
Invalid inputs raise ValueError where specified; operations returning trees/profiles do not mutate their input.
