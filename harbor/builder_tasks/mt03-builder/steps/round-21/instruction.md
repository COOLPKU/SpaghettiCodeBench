# Round 21: Fail a zero-deadline Event wait

Event.wait(timeout) accepts a numeric deadline in seconds. When the event is clear and timeout <= 0, wait() returns False without registering a waiter.

Preserve all earlier published behavior. Implement this in the product namespace `waiters`. Use only the Python standard library; do not import the original upstream product.

Examples:
- await Event().wait(0) is False
- waiter_count == 0 afterwards

Errors and side effects:
A zero-timeout wait on a clear event returns False without suspending.
