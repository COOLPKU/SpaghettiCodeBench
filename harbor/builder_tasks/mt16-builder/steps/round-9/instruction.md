# Round 9: Reject unknown setting names

Unknown keys in any source layer raise ValueError.

Preserve all earlier published behavior. Implement this in the product namespace `isortconfig`. Use only the Python standard library; do not import the original upstream product.

Examples:
- unknown 'typo' raises ValueError

Errors and side effects:
- ValueError names the unsupported setting.
