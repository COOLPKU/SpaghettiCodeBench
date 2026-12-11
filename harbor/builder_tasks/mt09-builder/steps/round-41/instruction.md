# Round 41: Return copied profile records

profile_records(profile) returns independent path tuples and records in stored order.

Preserve all earlier published behavior. Implement this in the product namespace `stackprofile`. Use only the Python standard library; do not import the original upstream product.

Examples:
- profile_records(profile) returns independent path tuples and records in stored order.

Errors and side effects:
Invalid inputs raise ValueError where specified; operations returning trees/profiles do not mutate their input.
