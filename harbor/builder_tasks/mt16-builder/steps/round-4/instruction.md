# Round 4: Validate the line budget

line_length must be a positive integer; booleans and strings are rejected.

Preserve all earlier published behavior. Implement this in the product namespace `isortconfig`. Use only the Python standard library; do not import the original upstream product.

Examples:
- 0, -1, True and '80' raise ValueError

Errors and side effects:
- ValueError is raised during resolution, before a Config is returned.
