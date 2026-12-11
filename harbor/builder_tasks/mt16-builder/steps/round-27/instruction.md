# Round 27: Reject unknown environment names

A prefixed environment name that is not a supported setting raises ValueError.

Preserve all earlier published behavior. Implement this in the product namespace `isortconfig`. Use only the Python standard library; do not import the original upstream product.

Examples:
- ISORT_UNKNOWN_FIELD raises ValueError

Errors and side effects:
- ValueError names the unsupported setting.
