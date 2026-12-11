# Round 3: Aggregate frame occurrences

Provide aggregate_frames(samples), counting each frame-name occurrence across all stack paths.

Preserve all earlier published behavior. Implement this in the product namespace `stackprofile`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Provide aggregate_frames(samples), counting each frame-name occurrence across all stack paths.

Errors and side effects:
Invalid inputs raise ValueError where specified; operations returning trees/profiles do not mutate their input.
