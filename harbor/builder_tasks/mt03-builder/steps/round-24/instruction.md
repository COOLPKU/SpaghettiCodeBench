# Round 24: Acquire and expose Semaphore permits

Add Semaphore(value=1) with a read-only value property. acquire() takes one permit and returns True when a permit is available; value reflects the number of free permits.

Preserve all earlier published behavior. Implement this in the product namespace `waiters`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Semaphore(2).value == 2
- two acquire() calls leave value == 0

Errors and side effects:
A release transfers or restores one permit; context exit releases one permit.
