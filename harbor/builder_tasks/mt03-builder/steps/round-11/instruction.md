# Round 11: Wake a counted prefix of waiters

notify(n) with n greater than one but fewer than the pending count wakes exactly the first n waiters in FIFO order and returns n. The remaining waiters stay pending and counted.

Preserve all earlier published behavior. Implement this in the product namespace `waiters`. Use only the Python standard library; do not import the original upstream product.

Examples:
- three waiters, notify(2) == 2
- third waiter still pending, waiter_count == 1

Errors and side effects:
Invalid notification counts raise ValueError before changing pending waiters.
