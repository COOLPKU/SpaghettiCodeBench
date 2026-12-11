# Round 5: Count node hits and preserve child order

Each node exposes hits for records whose stack includes it, and child order follows first appearance; repeated paths do not create duplicate children.

Preserve all earlier published behavior. Implement this in the product namespace `stackprofile`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Each node exposes hits for records whose stack includes it, and child order follows first appearance; repeated paths do not create duplicate children.

Errors and side effects:
Invalid inputs raise ValueError where specified; operations returning trees/profiles do not mutate their input.
