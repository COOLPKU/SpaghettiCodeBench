# Round 7: Find frames by name

Provide find_frame(tree, name), returning the first preorder match or None when absent.

Preserve all earlier published behavior. Implement this in the product namespace `stackprofile`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Provide find_frame(tree, name), returning the first preorder match or None when absent.

Errors and side effects:
Invalid inputs raise ValueError where specified; operations returning trees/profiles do not mutate their input.
