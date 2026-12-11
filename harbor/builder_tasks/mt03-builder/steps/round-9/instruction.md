# Round 9: Reject invalid notify counts

notify(n) must reject a bool or a negative integer with ValueError before touching any waiter. Valid counts are nonnegative, non-bool integers.

Preserve all earlier published behavior. Implement this in the product namespace `waiters`. Use only the Python standard library; do not import the original upstream product.

Examples:
- notify(True) raises ValueError
- notify(-1) raises ValueError and leaves waiters unchanged

Errors and side effects:
Invalid notification counts raise ValueError before changing pending waiters.
