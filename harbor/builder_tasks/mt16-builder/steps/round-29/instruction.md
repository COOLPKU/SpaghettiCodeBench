# Round 29: Parse boolean strings

Environment boolean settings accept documented spellings instead of Python truthiness; explicit configuration values remain strict booleans.

Preserve all earlier published behavior. Implement this in the product namespace `isortconfig`. Use only the Python standard library; do not import the original upstream product.

Examples:
- environment 'false' is False, 'yes' is True; explicit 'false' raises

Errors and side effects:
- ValueError for an unrecognized environment spelling or a non-boolean explicit value.
