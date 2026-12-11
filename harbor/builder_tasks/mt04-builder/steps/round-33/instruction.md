# Round 33: Classify bodyless statuses

`is_no_body_status` identifies informational, 204, and 304 statuses that cannot carry a payload.

Preserve all earlier published behavior. Implement this in the product namespace `tornado_core`. Use only the Python standard library; do not import the original upstream product.

Examples:
- 100, 204, and 304 are bodyless
- 200 is not

Errors and side effects:
All other codes permit a body.
