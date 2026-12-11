# Round 17: Start an Event in the clear state

Add Event with is_set() reporting the current flag. A new Event is clear, so is_set() returns False.

Preserve all earlier published behavior. Implement this in the product namespace `waiters`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Event().is_set() is False

Errors and side effects:
set and clear update the event flag; set does not affect later waits after clear.
