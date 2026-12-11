# Round 8: Treat notify(0) as a no-op

notify(n) accepts zero as a valid no-op: notify(0) wakes nobody, returns zero, and leaves pending waiters counted.

Preserve all earlier published behavior. Implement this in the product namespace `waiters`. Use only the Python standard library; do not import the original upstream product.

Examples:
- notify(0) == 0 with one pending waiter
- the waiter remains pending until a later notify()

Errors and side effects:
Invalid notification counts raise ValueError before changing pending waiters.
