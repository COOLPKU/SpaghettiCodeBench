# Round 26: Count blocked Semaphore acquisitions

When no permit is free, acquire() suspends and increments waiter_count. Releasing a permit completes the oldest blocked acquisition, which returns True, and waiter_count returns to zero.

Preserve all earlier published behavior. Implement this in the product namespace `waiters`. Use only the Python standard library; do not import the original upstream product.

Examples:
- exhausted semaphore: pending acquire -> waiter_count == 1
- release() completes it and count returns to 0

Errors and side effects:
A release transfers or restores one permit; context exit releases one permit.
