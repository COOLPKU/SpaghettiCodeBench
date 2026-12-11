# Round 19: Reset an Event with clear

Event.clear() resets the flag so is_set() returns False. A previously set event becomes clear again.

Preserve all earlier published behavior. Implement this in the product namespace `waiters`. Use only the Python standard library; do not import the original upstream product.

Examples:
- set then clear leaves is_set() False

Errors and side effects:
set and clear update the event flag; set does not affect later waits after clear.
