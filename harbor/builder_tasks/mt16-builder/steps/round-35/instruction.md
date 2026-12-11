# Round 35: Expand user directories for discovery

A leading ~ in the discovery directory expands to the user's home.

Preserve all earlier published behavior. Implement this in the product namespace `isortconfig`. Use only the Python standard library; do not import the original upstream product.

Examples:
- discover_config('~') finds 97

Errors and side effects:
- No error; ordinary relative paths are unchanged.
