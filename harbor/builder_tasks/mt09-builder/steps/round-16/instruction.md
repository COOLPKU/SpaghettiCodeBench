# Round 16: Include zero-cost report rows

tree_report accepts include_zero=True to retain zero-cost nodes; by default it omits them.

Preserve all earlier published behavior. Implement this in the product namespace `stackprofile`. Use only the Python standard library; do not import the original upstream product.

Examples:
- tree_report accepts include_zero=True to retain zero-cost nodes; by default it omits them.

Errors and side effects:
Invalid inputs raise ValueError where specified; operations returning trees/profiles do not mutate their input.
