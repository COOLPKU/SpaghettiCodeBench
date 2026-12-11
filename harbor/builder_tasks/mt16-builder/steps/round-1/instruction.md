# Round 1: Default line budget

load_config() resolves line_length to 79 when no source supplies a value.

Preserve all earlier published behavior. Implement this in the product namespace `isortconfig`. Use only the Python standard library; do not import the original upstream product.

Examples:
- load_config().line_length is 79

Errors and side effects:
- No input; the default is a plain integer.
