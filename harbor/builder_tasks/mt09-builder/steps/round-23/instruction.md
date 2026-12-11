# Round 23: Format display paths

display_path(frame_names) joins names with ' -> '; empty input produces an empty string.

Preserve all earlier published behavior. Implement this in the product namespace `stackprofile`. Use only the Python standard library; do not import the original upstream product.

Examples:
- display_path(frame_names) joins names with ' -> '; empty input produces an empty string.

Errors and side effects:
Invalid inputs raise ValueError where specified; operations returning trees/profiles do not mutate their input.
