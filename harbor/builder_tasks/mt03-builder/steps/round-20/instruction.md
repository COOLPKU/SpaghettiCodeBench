# Round 20: Wake every Event waiter on set

Event.set() releases all currently pending wait() calls, each resolving to True. The release happens in one scheduling step, so every waiter registered before set() completes without a further notification.

Preserve all earlier published behavior. Implement this in the product namespace `waiters`. Use only the Python standard library; do not import the original upstream product.

Examples:
- two pending waiters both resolve True
- no further set() is needed for either waiter

Errors and side effects:
set and clear update the event flag; set does not affect later waits after clear.
