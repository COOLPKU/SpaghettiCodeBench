# Round 11: Bound traversal depth

walk_tree accepts max_depth with root at depth zero, rejects negative bounds, and omits deeper descendants.

Preserve all earlier published behavior. Implement this in the product namespace `stackprofile`. Use only the Python standard library; do not import the original upstream product.

Examples:
- walk_tree accepts max_depth with root at depth zero, rejects negative bounds, and omits deeper descendants.

Errors and side effects:
Invalid inputs raise ValueError where specified; operations returning trees/profiles do not mutate their input.
