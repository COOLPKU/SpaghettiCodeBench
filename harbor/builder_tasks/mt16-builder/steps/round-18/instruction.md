# Round 18: Reject non-configuration comparisons

differences() raises TypeError for a non-Config argument.

Preserve all earlier published behavior. Implement this in the product namespace `isortconfig`. Use only the Python standard library; do not import the original upstream product.

Examples:
- differences(dict) raises TypeError

Errors and side effects:
- TypeError for a non-Config argument.
