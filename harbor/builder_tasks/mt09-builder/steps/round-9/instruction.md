# Round 9: Select matching non-root frames

Provide select_frames(tree, predicate), returning matching non-root nodes in preorder.

Preserve all earlier published behavior. Implement this in the product namespace `stackprofile`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Provide select_frames(tree, predicate), returning matching non-root nodes in preorder.

Errors and side effects:
Invalid inputs raise ValueError where specified; operations returning trees/profiles do not mutate their input.
