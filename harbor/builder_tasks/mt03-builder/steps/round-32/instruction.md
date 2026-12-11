# Round 32: Expose Semaphore locked state

Add Semaphore.locked() -> bool, returning True exactly when value is zero and False when a permit is available.

Preserve all earlier published behavior. Implement this in the product namespace `waiters`. Use only the Python standard library; do not import the original upstream product.

Examples:
- initially unlocked semaphore reports False
- after taking its only permit it reports True

Errors and side effects:
A release transfers or restores one permit; context exit releases one permit.
