# Round 29: Fail a zero-deadline Semaphore acquire

acquire(timeout) accepts a numeric deadline in seconds. With no free permit and timeout <= 0, acquire() returns False without registering a waiter or changing value.

Preserve all earlier published behavior. Implement this in the product namespace `waiters`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Semaphore(0).acquire(0) is False
- waiter_count == 0 and value == 0

Errors and side effects:
A zero-timeout acquire returns False without consuming a permit.
