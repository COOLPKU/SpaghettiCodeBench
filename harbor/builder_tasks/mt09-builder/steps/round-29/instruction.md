# Round 29: Emit deterministic profile JSON

Profile.to_json() emits compact deterministic JSON with sorted mapping keys and preserved sample order.

Preserve all earlier published behavior. Implement this in the product namespace `stackprofile`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Profile.to_json() emits compact deterministic JSON with sorted mapping keys and preserved sample order.

Errors and side effects:
Invalid inputs raise ValueError where specified; operations returning trees/profiles do not mutate their input.
