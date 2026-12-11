# Round 15: Limit reports with stable ties

tree_report accepts a nonnegative limit applied after ranking; equal-cost rows keep preorder.

Preserve all earlier published behavior. Implement this in the product namespace `stackprofile`. Use only the Python standard library; do not import the original upstream product.

Examples:
- tree_report accepts a nonnegative limit applied after ranking; equal-cost rows keep preorder.

Errors and side effects:
Invalid inputs raise ValueError where specified; operations returning trees/profiles do not mutate their input.
