# Round 30: Summarize profile data

Profile.summary() returns exactly sample_count, total_duration, and distinct_stack_count derived from stored records.

Preserve all earlier published behavior. Implement this in the product namespace `stackprofile`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Profile.summary() returns exactly sample_count, total_duration, and distinct_stack_count derived from stored records.

Errors and side effects:
Invalid inputs raise ValueError where specified; operations returning trees/profiles do not mutate their input.
