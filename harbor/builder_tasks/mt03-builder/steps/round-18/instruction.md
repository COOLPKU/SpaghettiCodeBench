# Round 18: Make Event.set persistent

Event.set() sets the flag so is_set() returns True, and a wait() started after set() resolves to True immediately without suspending.

Preserve all earlier published behavior. Implement this in the product namespace `waiters`. Use only the Python standard library; do not import the original upstream product.

Examples:
- event.set(); event.is_set() is True
- await event.wait() is True after set()

Errors and side effects:
set and clear update the event flag; set does not affect later waits after clear.
