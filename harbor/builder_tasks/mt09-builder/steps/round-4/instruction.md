# Round 4: Compute inclusive and self tree costs

Provide build_tree(samples) with a '<root>' node and ordered children; each node reports inclusive_time and self_time for the supplied weighted paths.

Preserve all earlier published behavior. Implement this in the product namespace `stackprofile`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Provide build_tree(samples) with a '<root>' node and ordered children; each node reports inclusive_time and self_time for the supplied weighted paths.

Errors and side effects:
Invalid inputs raise ValueError where specified; operations returning trees/profiles do not mutate their input.
