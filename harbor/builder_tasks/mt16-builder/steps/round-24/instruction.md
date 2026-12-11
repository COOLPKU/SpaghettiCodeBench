# Round 24: Reject conflicting settings locations

settings_files cannot be combined with settings_file or settings_path.

Preserve all earlier published behavior. Implement this in the product namespace `isortconfig`. Use only the Python standard library; do not import the original upstream product.

Examples:
- settings_files plus settings_path raises ValueError

Errors and side effects:
- ValueError for conflicting locations.
