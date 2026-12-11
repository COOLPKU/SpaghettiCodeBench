# Round 14: Rank self-cost reports

tree_report supports self_time as an alternate descending metric and rejects unknown metrics.

Preserve all earlier published behavior. Implement this in the product namespace `stackprofile`. Use only the Python standard library; do not import the original upstream product.

Examples:
- tree_report supports self_time as an alternate descending metric and rejects unknown metrics.

Errors and side effects:
Invalid inputs raise ValueError where specified; operations returning trees/profiles do not mutate their input.
