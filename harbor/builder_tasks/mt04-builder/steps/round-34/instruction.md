# Round 34: Apply the body policy

`response_body_allowed` combines method and status rules; HEAD or a bodyless status forbids bytes.

Preserve all earlier published behavior. Implement this in the product namespace `tornado_core`. Use only the Python standard library; do not import the original upstream product.

Examples:
- HEAD forbids bytes
- 204 forbids bytes
- GET 200 allows bytes

Errors and side effects:
Method comparison is case-insensitive.
