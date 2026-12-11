# Round 10: Cancel pending waiters without a count

Add Condition.cancel_waiters(), cancelling every currently pending waiter. Cancelled wait() calls propagate asyncio.CancelledError; the method has no return value.

Preserve all earlier published behavior. Implement this in the product namespace `waiters`. Use only the Python standard library; do not import the original upstream product.

Examples:
- all pending wait tasks receive CancelledError
- waiter_count returns to zero

Errors and side effects:
Invalid notification counts raise ValueError before changing pending waiters.
