# Round 23: Cancel all pending Event waiters

Add Event.cancel_waiters() -> int, cancelling every currently pending wait() task and returning the number cancelled. Repeated calls with no pending waiters return zero; the event flag is unchanged.

Preserve all earlier published behavior. Implement this in the product namespace `waiters`. Use only the Python standard library; do not import the original upstream product.

Examples:
- two pending waits: cancel_waiters() returns 2
- the flag remains clear and a second call returns 0

Errors and side effects:
cancel_waiters cancels pending tasks without changing the event flag.
