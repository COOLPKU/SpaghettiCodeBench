# Round 41: Select paths by glob

is_skipped() applies negative skip globs and positive include globs to directory-relative POSIX paths; directories stay traversable.

Preserve all earlier published behavior. Implement this in the product namespace `isortconfig`. Use only the Python standard library; do not import the original upstream product.

Examples:
- include *.py, skip test_*, directories traversable

Errors and side effects:
- No error; negative skips win over positive includes.
