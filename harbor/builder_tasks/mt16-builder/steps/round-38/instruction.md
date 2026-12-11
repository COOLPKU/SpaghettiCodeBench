# Round 38: Expand bracket source-root globs

src_paths also expands ? and bracket-class globs, preserving pattern order and deduplicating.

Preserve all earlier published behavior. Implement this in the product namespace `isortconfig`. Use only the Python standard library; do not import the original upstream product.

Examples:
- bracket class plus duplicate plus missing

Errors and side effects:
- No error; duplicate matches are removed.
