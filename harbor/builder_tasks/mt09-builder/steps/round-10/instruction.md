# Round 10: Prune unmatched branches

Provide prune_tree(tree, predicate) as a deep copy that retains matches, necessary ancestors, and the root while removing unmatched empty branches.

Preserve all earlier published behavior. Implement this in the product namespace `stackprofile`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Provide prune_tree(tree, predicate) as a deep copy that retains matches, necessary ancestors, and the root while removing unmatched empty branches.

Errors and side effects:
Invalid inputs raise ValueError where specified; operations returning trees/profiles do not mutate their input.
