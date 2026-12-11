# Round 17: Compare effective configurations

differences() returns differing exported fields as (self, other) pairs.

Preserve all earlier published behavior. Implement this in the product namespace `isortconfig`. Use only the Python standard library; do not import the original upstream product.

Examples:
- only line_length differs

Errors and side effects:
- No error; equal configurations produce an empty mapping.
