# Round 24: Validate status codes

`normalize_status` returns an integer HTTP status in 100-599 and rejects anything else.

Preserve all earlier published behavior. Implement this in the product namespace `tornado_core`. Use only the Python standard library; do not import the original upstream product.

Examples:
- 204 is returned unchanged
- 700 raises ValueError
- True raises ValueError

Errors and side effects:
Booleans and non-integers are not valid statuses.
