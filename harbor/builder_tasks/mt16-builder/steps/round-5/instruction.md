# Round 5: Default and validate the wrap budget

wrap_length defaults to 0 and rejects negative integers.

Preserve all earlier published behavior. Implement this in the product namespace `isortconfig`. Use only the Python standard library; do not import the original upstream product.

Examples:
- wrap_length=0; -1 raises ValueError

Errors and side effects:
- ValueError for negative wrap_length.
