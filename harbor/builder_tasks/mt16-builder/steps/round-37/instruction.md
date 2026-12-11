# Round 37: Expand source-root globs

src_paths expands * glob patterns in lexicographic POSIX order.

Preserve all earlier published behavior. Implement this in the product namespace `isortconfig`. Use only the Python standard library; do not import the original upstream product.

Examples:
- 'pkg*' expands to pkg1 then pkg2

Errors and side effects:
- Non-glob paths remain literal even when missing.
