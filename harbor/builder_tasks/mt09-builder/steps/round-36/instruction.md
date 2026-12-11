# Round 36: List profile frame names

profile_frame_names(profile) returns frame names in tree preorder, including the synthetic root.

Preserve all earlier published behavior. Implement this in the product namespace `stackprofile`. Use only the Python standard library; do not import the original upstream product.

Examples:
- profile_frame_names(profile) returns frame names in tree preorder, including the synthetic root.

Errors and side effects:
Invalid inputs raise ValueError where specified; operations returning trees/profiles do not mutate their input.
