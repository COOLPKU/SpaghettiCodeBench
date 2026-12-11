# Round 31: Release a Semaphore through async with

Semaphore supports async context management: entering acquires one permit and yields the semaphore, and exiting releases it. After a normal block exit, value is restored.

Preserve all earlier published behavior. Implement this in the product namespace `waiters`. Use only the Python standard library; do not import the original upstream product.

Examples:
- inside the block value == 0, after it value == 1
- the yielded object is the semaphore itself

Errors and side effects:
A release transfers or restores one permit; context exit releases one permit.
