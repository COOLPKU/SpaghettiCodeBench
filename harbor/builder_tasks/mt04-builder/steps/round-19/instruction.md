# Round 19: Merge Vary names

`merge_vary` adds a name to `Vary` when absent case-insensitively, preserving the list, and leaves `*` untouched.

Preserve all earlier published behavior. Implement this in the product namespace `tornado_core`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Vary: Origin then merge Accept-Encoding gives "Origin, Accept-Encoding"
- Vary: * stays "*"

Errors and side effects:
Existing order is preserved.
