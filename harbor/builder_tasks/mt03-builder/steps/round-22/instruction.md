# Round 22: Count pending Event waiters

Event.waiter_count reports how many wait() calls are currently pending. A fresh event reports zero; a suspended wait raises it to one; after set() releases the waiter it returns to zero.

Preserve all earlier published behavior. Implement this in the product namespace `waiters`. Use only the Python standard library; do not import the original upstream product.

Examples:
- fresh event waiter_count == 0
- one pending wait -> 1, after set -> 0

Errors and side effects:
set and clear update the event flag; set does not affect later waits after clear.
