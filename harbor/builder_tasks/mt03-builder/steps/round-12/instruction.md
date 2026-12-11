# Round 12: Cancel all pending Condition waiters

Add Condition.cancel_waiters() that cancels every pending waiter and returns how many it cancelled. Cancelled wait() calls raise asyncio.CancelledError. Calling it again with no pending waiters returns 0.

Preserve all earlier published behavior. Implement this in the product namespace `waiters`. Use only the Python standard library; do not import the original upstream product.

Examples:
- two pending waiters: cancel_waiters() == 2
- second call returns 0

Errors and side effects:
Notifications affect only pending waiters; completed wait tasks do not resume again.
