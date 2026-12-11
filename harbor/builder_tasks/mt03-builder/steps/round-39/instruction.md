# Round 39: Reject negative Queue capacity

Queue(maxsize) requires a nonnegative, non-bool integer. A negative maxsize raises ValueError at construction.

Preserve all earlier published behavior. Implement this in the product namespace `waiters`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Queue(-1) raises ValueError

Errors and side effects:
Negative or bool maxsize values raise ValueError before construction.
