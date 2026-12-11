# Round 27: Hand released permits to the oldest waiter

release() transfers the permit directly to the earliest blocked acquisition instead of incrementing value. The first blocked acquire returns True while later blocked acquires remain pending until further releases.

Preserve all earlier published behavior. Implement this in the product namespace `waiters`. Use only the Python standard library; do not import the original upstream product.

Examples:
- two blocked acquires, one release: first completes, second pending
- second release completes the second and value stays 0

Errors and side effects:
A release transfers or restores one permit; context exit releases one permit.
