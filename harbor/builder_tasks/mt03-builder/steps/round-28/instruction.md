# Round 28: Cancel all blocked Semaphore acquisitions

Add Semaphore.cancel_waiters() -> int, cancelling every blocked acquire() task and returning the number cancelled. Cancelled acquisitions consume no permits.

Preserve all earlier published behavior. Implement this in the product namespace `waiters`. Use only the Python standard library; do not import the original upstream product.

Examples:
- two blocked acquires: cancel_waiters() returns 2
- waiter_count becomes zero and value stays zero

Errors and side effects:
Cancelling blocked acquisitions consumes no permits.
