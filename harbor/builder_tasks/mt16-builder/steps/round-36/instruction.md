# Round 36: Expand user directories in source roots

src_paths entries beginning with ~ expand against the user's home.

Preserve all earlier published behavior. Implement this in the product namespace `isortconfig`. Use only the Python standard library; do not import the original upstream product.

Examples:
- '~/lib' becomes <home>/lib

Errors and side effects:
- No error; ~ in the middle of a path is not expanded.
