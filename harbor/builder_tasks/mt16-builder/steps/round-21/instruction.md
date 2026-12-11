# Round 21: Reject non-object JSON

A non-object top-level JSON value raises ValueError.

Preserve all earlier published behavior. Implement this in the product namespace `isortconfig`. Use only the Python standard library; do not import the original upstream product.

Examples:
- JSON array raises ValueError

Errors and side effects:
- ValueError for a non-object document.
