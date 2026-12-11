# Round 34: Validate discovery depth

config_search_depth must be a positive integer; zero, negatives, booleans and strings raise ValueError.

Preserve all earlier published behavior. Implement this in the product namespace `isortconfig`. Use only the Python standard library; do not import the original upstream product.

Examples:
- 0, -1, True and '2' raise ValueError

Errors and side effects:
- ValueError for an invalid depth.
