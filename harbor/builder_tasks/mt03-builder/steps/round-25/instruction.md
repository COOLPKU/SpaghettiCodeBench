# Round 25: Reject invalid Semaphore permits

Semaphore(value) accepts only a nonnegative, non-bool integer. Negative values and booleans raise ValueError at construction.

Preserve all earlier published behavior. Implement this in the product namespace `waiters`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Semaphore(-1) raises ValueError
- Semaphore(True) raises ValueError

Errors and side effects:
Negative or bool initial permit counts raise ValueError before construction.
