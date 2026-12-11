# Round 28: Prune by minimum inclusive cost

prune_by_cost(tree, minimum) removes nodes below a finite nonnegative minimum while retaining ancestors of qualifying descendants.

Preserve all earlier published behavior. Implement this in the product namespace `stackprofile`. Use only the Python standard library; do not import the original upstream product.

Examples:
- prune_by_cost(tree, minimum) removes nodes below a finite nonnegative minimum while retaining ancestors of qualifying descendants.

Errors and side effects:
Invalid inputs raise ValueError where specified; operations returning trees/profiles do not mutate their input.
