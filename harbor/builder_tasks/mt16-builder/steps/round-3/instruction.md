# Round 3: Override the line budget

An explicit line_length replaces the default value.

Preserve all earlier published behavior. Implement this in the product namespace `isortconfig`. Use only the Python standard library; do not import the original upstream product.

Examples:
- explicit line_length 88 wins over 79

Errors and side effects:
- Explicit values are applied last.
