# Round 16: Return the current predicate when wait_for times out

Condition.wait_for(predicate, timeout) returns the predicate's latest falsy value when the wait reaches its timeout, without leaving a pending waiter.

Preserve all earlier published behavior. Implement this in the product namespace `waiters`. Use only the Python standard library; do not import the original upstream product.

Examples:
- a false predicate with timeout=0 returns False
- waiter_count remains zero after the timeout

Errors and side effects:
A wait_for timeout returns its latest predicate value and leaves no pending waiter.
