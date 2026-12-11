# Round 13: Rank inclusive-cost reports

tree_report(tree) ranks nonzero inclusive_time rows descending, retaining preorder for ties.

Preserve all earlier published behavior. Implement this in the product namespace `stackprofile`. Use only the Python standard library; do not import the original upstream product.

Examples:
- tree_report(tree) ranks nonzero inclusive_time rows descending, retaining preorder for ties.

Errors and side effects:
Invalid inputs raise ValueError where specified; operations returning trees/profiles do not mutate their input.
