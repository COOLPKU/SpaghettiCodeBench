# Round 7: Fail a zero-deadline wait immediately

Condition.wait(timeout) accepts a numeric deadline in seconds. timeout <= 0 must not suspend: wait() returns False without retaining a waiter, so waiter_count is immediately zero.

Preserve all earlier published behavior. Implement this in the product namespace `waiters`. Use only the Python standard library; do not import the original upstream product.

Examples:
- await condition.wait(0) is False
- waiter_count == 0 after the call

Errors and side effects:
A non-positive wait timeout returns False without retaining a waiter.
