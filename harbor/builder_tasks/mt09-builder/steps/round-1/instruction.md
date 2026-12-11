# Round 1: Aggregate weighted stack durations

Provide aggregate_weighted(samples), accepting (stack, duration) records and summing durations for equal stack tuples.

Preserve all earlier published behavior. Implement this in the product namespace `stackprofile`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Provide aggregate_weighted(samples), accepting (stack, duration) records and summing durations for equal stack tuples.

Errors and side effects:
Invalid inputs raise ValueError where specified; operations returning trees/profiles do not mutate their input.
