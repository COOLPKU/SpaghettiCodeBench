# Round 30: Restore permits when no waiter exists

release() with no blocked acquisition increments value by one. The restored permit can then be acquired normally.

Preserve all earlier published behavior. Implement this in the product namespace `waiters`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Semaphore(0).release(); value == 1
- the next acquire() succeeds

Errors and side effects:
Release with no blocked waiter increments the available permit count.
