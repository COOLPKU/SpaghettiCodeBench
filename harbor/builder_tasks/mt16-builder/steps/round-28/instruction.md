# Round 28: Default to the process environment

from_env() reads os.environ when no mapping is supplied.

Preserve all earlier published behavior. Implement this in the product namespace `isortconfig`. Use only the Python standard library; do not import the original upstream product.

Examples:
- process environment supplies 95

Errors and side effects:
- No error; os.environ is read.
